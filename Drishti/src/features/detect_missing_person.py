"""
detect_missing_person.py — Real-time Missing Person Detection
=============================================================
Standalone script that watches one or more CCTV video sources and
checks every frame against the 'missing_persons' collection in Firebase.

When a person is found:
  - Prints a prominent log with face-distance score
  - Updates the Firebase document:  found=True, foundAt, foundByCam, status='found'
  - Re-polls Firebase every 60 seconds for new/updated entries

Requirements
------------
    pip install face_recognition opencv-python firebase-admin requests

Usage
-----
    # Single video file:
    python detect_missing_person.py --video "video.mp4" --visualize

    # Two cameras with labels:
    python detect_missing_person.py --camera gate=0 --camera platform=rtsp://...

    # Video + live camera:
    python detect_missing_person.py --video footage.mp4 --camera entrance=1

Press ESC (with --visualize) or Ctrl+C to stop.
"""

import cv2
import numpy as np
import argparse
import threading
import time
import os
import datetime

# ── Optional dependencies ────────────────────────────────────────────────────
try:
    import face_recognition
    FACE_RECOGNITION_AVAILABLE = True
except ImportError:
    FACE_RECOGNITION_AVAILABLE = False
    print("[ERROR] 'face_recognition' not installed.")
    print("        Install: pip install face_recognition")

try:
    import requests as _requests
    REQUESTS_AVAILABLE = True
except ImportError:
    _requests = None
    REQUESTS_AVAILABLE = False
    print("[ERROR] 'requests' not installed. Install: pip install requests")

# ── Firebase ─────────────────────────────────────────────────────────────────
try:
    from src.features.firebase_alert_sender import FirebaseAlertSender
except ImportError:
    try:
        from firebase_alert_sender import FirebaseAlertSender
    except Exception:
        FirebaseAlertSender = None

if FirebaseAlertSender is not None:
    _firebase_sender   = FirebaseAlertSender()
    FIREBASE_AVAILABLE = _firebase_sender.db is not None
else:
    _firebase_sender   = None
    FIREBASE_AVAILABLE = False

# ── Tunable constants ─────────────────────────────────────────────────────────
POLL_INTERVAL    = 60    # seconds between Firebase re-fetches
CHECK_EVERY_N    = 5     # scan every N frames (trade-off: speed vs latency)
FACE_TOLERANCE   = 0.68  # face distance threshold (0=perfect, 1=anything)
                          # 0.68 works well for crowd/angled/partial faces
FACE_UPSAMPLE    = 2     # HOG upsample passes (2 = finds smaller faces)
REF_MAX_DIM      = 800   # resize reference photos to this before HOG encoding


# ===========================================================================
# Helpers
# ===========================================================================

def _resize_for_hog(img_rgb, max_dim=REF_MAX_DIM):
    """Scale image so its longest side <= max_dim (HOG optimal range ~500-800px)."""
    h, w = img_rgb.shape[:2]
    scale = max_dim / max(h, w)
    if scale >= 1.0:
        return img_rgb
    return cv2.resize(img_rgb, (int(w * scale), int(h * scale)))


def _encode_from_url(url):
    """Download a Cloudinary image URL and return a face encoding (or None)."""
    try:
        resp = _requests.get(url, timeout=10)
        if resp.status_code != 200:
            print(f"[MISSING_PERSON] Download failed (HTTP {resp.status_code}): {url}")
            return None
        arr = np.frombuffer(resp.content, np.uint8)
        bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if bgr is None:
            print(f"[MISSING_PERSON] Cannot decode image: {url}")
            return None
        rgb   = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        small = _resize_for_hog(rgb)

        # Try upsample 1 → 2 → 3 so both small portrait and large full-body photos work
        for ups in [1, 2, 3]:
            locs = face_recognition.face_locations(small,
                                                    number_of_times_to_upsample=ups,
                                                    model='hog')
            if locs:
                encs = face_recognition.face_encodings(small, locs)
                if encs:
                    return encs[0]

        print(f"[MISSING_PERSON] No face found in reference photo: {url}")
        return None
    except Exception as e:
        print(f"[MISSING_PERSON] Encoding error: {e}")
        return None


def _mark_found_in_firebase(doc_id, name, cam_id):
    """Write found=True to the Firestore document."""
    if _firebase_sender is None or _firebase_sender.db is None:
        return
    try:
        _firebase_sender.db.collection('missing_persons').document(doc_id).update({
            'found':      True,
            'foundAt':    datetime.datetime.utcnow().isoformat(),
            'foundByCam': cam_id,
            'status':     'found',
        })
        print(f"[MISSING_PERSON] Firebase updated — '{name}' marked as FOUND (cam: {cam_id})")
    except Exception as e:
        print(f"[MISSING_PERSON] Firebase update failed: {e}")


# ===========================================================================
# MissingPersonMatcher
# ===========================================================================

class MissingPersonMatcher:
    """
    Maintains a thread-safe cache of face encodings from Firebase's
    'missing_persons' collection and matches them against camera frames.
    """

    def __init__(self):
        self._lock       = threading.Lock()
        self._encodings  = {}   # doc_id -> {encoding, name, imageUrl}
        self._stop_event = threading.Event()
        self._check_sem  = threading.Semaphore(1)   # 1 HOG scan at a time
        self.enabled     = (
            FIREBASE_AVAILABLE
            and FACE_RECOGNITION_AVAILABLE
            and REQUESTS_AVAILABLE
        )
        if not self.enabled:
            missing = []
            if not FIREBASE_AVAILABLE:        missing.append("Firebase")
            if not FACE_RECOGNITION_AVAILABLE: missing.append("face_recognition")
            if not REQUESTS_AVAILABLE:         missing.append("requests")
            print(f"[MISSING_PERSON] DISABLED — missing: {', '.join(missing)}")

    # ── Lifecycle ─────────────────────────────────────────────────────────────
    def start(self):
        if not self.enabled:
            return
        print("[MISSING_PERSON] Loading missing persons from Firebase (please wait)...")
        self._refresh()                         # blocking initial load
        threading.Thread(
            target=self._poll_loop,
            name="mp-poller", daemon=True
        ).start()
        print("[MISSING_PERSON] Matcher started.")

    def stop(self):
        self._stop_event.set()

    # ── Firebase polling ───────────────────────────────────────────────────────
    def _poll_loop(self):
        self._stop_event.wait(timeout=POLL_INTERVAL)   # first wait after blocking load
        while not self._stop_event.is_set():
            self._refresh()
            self._stop_event.wait(timeout=POLL_INTERVAL)

    def _refresh(self):
        """Fetch all unfound missing persons and build / update face encodings."""
        if not FIREBASE_AVAILABLE or _firebase_sender.db is None:
            return
        try:
            db = _firebase_sender.db
            try:
                from google.cloud.firestore_v1.base_query import FieldFilter
                docs = db.collection('missing_persons') \
                         .where(filter=FieldFilter('found', '==', False)) \
                         .stream()
            except ImportError:
                docs = db.collection('missing_persons') \
                         .where('found', '==', False) \
                         .stream()

            new_cache = {}
            for doc in docs:
                doc_id    = doc.id
                data      = doc.to_dict()
                name      = data.get('name', 'Unknown')
                image_url = data.get('imageUrl', '')

                if not image_url:
                    print(f"[MISSING_PERSON] Skip '{name}' — no imageUrl")
                    continue

                # Reuse existing encoding if URL is unchanged
                with self._lock:
                    existing = self._encodings.get(doc_id)
                if existing and existing.get('imageUrl') == image_url:
                    new_cache[doc_id] = existing
                    print(f"[MISSING_PERSON] Cached: '{name}'")
                    continue

                # Download & encode
                print(f"[MISSING_PERSON] Encoding photo for '{name}'...")
                enc = _encode_from_url(image_url)
                if enc is not None:
                    new_cache[doc_id] = {
                        'encoding': enc,
                        'name':     name,
                        'imageUrl': image_url,
                    }
                    print(f"[MISSING_PERSON] Ready: '{name}' (doc: {doc_id})")
                else:
                    print(f"[MISSING_PERSON] WARNING: Could not encode '{name}' "
                          f"— photo may lack a detectable face")

            with self._lock:
                self._encodings = new_cache
            print(f"[MISSING_PERSON] {len(new_cache)} person(s) being tracked.")
        except Exception as e:
            print(f"[MISSING_PERSON] Firebase refresh error: {e}")

    # ── Per-frame matching ────────────────────────────────────────────────────
    def check_frame(self, cam_id, frame_bgr):
        """
        Scan a BGR frame for any missing person.
        Marks matched persons as found in Firebase.
        Returns list of matched doc_ids.
        """
        if not self.enabled:
            return []

        with self._lock:
            if not self._encodings:
                return []
            snapshot = dict(self._encodings)

        # Allow only 1 concurrent HOG scan to prevent CPU overload
        if not self._check_sem.acquire(blocking=False):
            return []
        try:
            rgb   = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
            small = _resize_for_hog(rgb)
            locs  = face_recognition.face_locations(
                small, number_of_times_to_upsample=FACE_UPSAMPLE, model='hog'
            )
            if not locs:
                return []
            frame_encs = face_recognition.face_encodings(small, locs)
        except Exception as e:
            print(f"[MISSING_PERSON] Detection error: {e}")
            return []
        finally:
            self._check_sem.release()

        matched = []
        for doc_id, info in snapshot.items():
            distances = face_recognition.face_distance(frame_encs, info['encoding'])
            if len(distances) > 0 and float(min(distances)) <= FACE_TOLERANCE:
                dist = float(min(distances))
                name = info['name']
                print(f"\n{'='*60}")
                print(f"  [MISSING PERSON FOUND]  {name}")
                print(f"  Camera: {cam_id}   Distance: {dist:.3f}   Doc: {doc_id}")
                print(f"{'='*60}\n")
                matched.append(doc_id)
                # Remove from cache immediately to avoid double-firing
                with self._lock:
                    self._encodings.pop(doc_id, None)
                # Update Firebase in a thread so we don't block the camera loop
                threading.Thread(
                    target=_mark_found_in_firebase,
                    args=(doc_id, name, cam_id),
                    daemon=True
                ).start()
        return matched


# ===========================================================================
# CameraWorker
# ===========================================================================

class CameraWorker:
    """Opens one video/camera source and runs missing-person detection."""

    TILE_W = 640
    TILE_H = 360

    def __init__(self, cam_id, source, matcher, roi_str=None, visualize=False):
        self.cam_id    = cam_id
        self.source    = source
        self.matcher   = matcher
        self.roi_str   = roi_str
        self.visualize = visualize

        self._stop     = threading.Event()
        self._thread   = threading.Thread(
            target=self._run, name=f"mp-cam-{cam_id}", daemon=True)
        self._frame_lock   = threading.Lock()
        self._latest_frame = None
        self._frame_counter = 0

    def start(self): self._thread.start()
    def stop(self):  self._stop.set()
    def join(self, timeout=5): self._thread.join(timeout=timeout)

    def get_latest_frame(self):
        with self._frame_lock:
            return self._latest_frame.copy() if self._latest_frame is not None else None

    def _parse_roi(self, roi_str, shape):
        if roi_str:
            x, y, w, h = map(int, roi_str.split(','))
            return x, y, w, h
        return 0, 0, shape[1], shape[0]

    def _run(self):
        src = int(self.source) if isinstance(self.source, str) and self.source.isdigit() \
              else self.source
        cap = cv2.VideoCapture(src)
        if not cap.isOpened():
            print(f"[{self.cam_id}] ERROR: Cannot open source: {self.source}")
            return

        ret, frame = cap.read()
        if not ret:
            print(f"[{self.cam_id}] ERROR: Failed to read first frame.")
            cap.release()
            return

        rx, ry, rw, rh = self._parse_roi(self.roi_str, frame.shape)
        fps = cap.get(cv2.CAP_PROP_FPS) or 30
        src_name = os.path.basename(self.source) if isinstance(self.source, str) \
                   else f"camera_{self.source}"
        print(f"[{self.cam_id}] Started — {src_name} @ {fps:.0f}fps")

        while not self._stop.is_set():
            ret, frame = cap.read()
            if not ret:
                print(f"[{self.cam_id}] Stream ended.")
                break

            self._frame_counter += 1
            roi = frame[ry: ry + rh, rx: rx + rw]

            # Run face matching every CHECK_EVERY_N frames in a background thread
            if self._frame_counter % CHECK_EVERY_N == 0:
                threading.Thread(
                    target=self.matcher.check_frame,
                    args=(self.cam_id, roi.copy()),
                    daemon=True
                ).start()

            # Visualization tile
            if self.visualize:
                tile = cv2.resize(roi, (self.TILE_W, self.TILE_H))
                cv2.putText(tile, f"[{self.cam_id}] Missing Person Scan",
                            (8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 200), 2)
                with self._frame_lock:
                    self._latest_frame = tile

        cap.release()
        print(f"[{self.cam_id}] Worker stopped.")


# ===========================================================================
# Grid helpers
# ===========================================================================

def _compute_grid(n):
    if n == 1: return 1, 1
    cols = int(np.ceil(np.sqrt(n)))
    rows = int(np.ceil(n / cols))
    return rows, cols


def _build_grid(workers, rows, cols):
    blank = np.zeros((CameraWorker.TILE_H, CameraWorker.TILE_W, 3), np.uint8)
    grid_rows = []
    it = iter(workers)
    for _ in range(rows):
        row = []
        for _ in range(cols):
            w = next(it, None)
            f = w.get_latest_frame() if w else None
            row.append(f if f is not None else blank)
        grid_rows.append(np.hstack(row))
    return np.vstack(grid_rows)


# ===========================================================================
# CLI
# ===========================================================================

def _parse_source(arg):
    if '=' in arg:
        label, _, src = arg.partition('=')
        return label.strip(), src.strip()
    return None, arg.strip()


def _build_sources(video_args, camera_args):
    sources, idx = [], 0
    for arg in (video_args or []):
        label, src = _parse_source(arg)
        sources.append((label or f"cam{idx}", src)); idx += 1
    for arg in (camera_args or []):
        label, src = _parse_source(arg)
        if src.isdigit(): src = int(src)
        sources.append((label or f"cam{idx}", src)); idx += 1
    return sources


# ===========================================================================
# Main
# ===========================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Missing Person Detection from CCTV — Firebase backed")
    parser.add_argument('--video',  action='append', metavar='[label=]path',
                        help="Video file. Repeatable.")
    parser.add_argument('--camera', action='append', metavar='[label=]index_or_url',
                        help="Camera index or RTSP URL. Repeatable.")
    parser.add_argument('--roi',    type=str, default=None,
                        help="Region of interest: x,y,w,h")
    parser.add_argument('--visualize', action='store_true',
                        help="Show live camera window")
    args = parser.parse_args()

    sources = _build_sources(args.video, args.camera)
    if not sources:
        parser.error("Specify at least one --video or --camera source.")

    print(f"\n[SYSTEM] Missing Person Detection ACTIVE")
    print(f"  Cameras        : {len(sources)}")
    for cam_id, src in sources:
        print(f"    [{cam_id}] -> {src}")
    print(f"  Tolerance      : {FACE_TOLERANCE}")
    print(f"  Poll interval  : {POLL_INTERVAL}s")
    print(f"  Check every    : {CHECK_EVERY_N} frames")
    if args.visualize:
        print("  Press ESC to quit\n")

    matcher = MissingPersonMatcher()
    matcher.start()

    workers = []
    for cam_id, src in sources:
        w = CameraWorker(cam_id, src, matcher,
                         roi_str=args.roi, visualize=args.visualize)
        workers.append(w)
        w.start()

    if args.visualize:
        rows, cols = _compute_grid(len(workers))
        win = "Missing Person Monitor"
        cv2.namedWindow(win, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(win, CameraWorker.TILE_W * cols, CameraWorker.TILE_H * rows)
        try:
            while True:
                cv2.imshow(win, _build_grid(workers, rows, cols))
                if cv2.waitKey(30) & 0xFF == 27:
                    print("\n[SYSTEM] ESC — stopping...")
                    break
                if all(not w._thread.is_alive() for w in workers):
                    break
        except KeyboardInterrupt:
            print("\n[SYSTEM] Ctrl+C — stopping...")
        cv2.destroyAllWindows()
    else:
        try:
            while any(w._thread.is_alive() for w in workers):
                time.sleep(0.5)
        except KeyboardInterrupt:
            print("\n[SYSTEM] Ctrl+C — stopping...")

    for w in workers: w.stop()
    for w in workers: w.join()
    matcher.stop()
    print("[SYSTEM] Stopped. Goodbye.")


if __name__ == "__main__":
    main()
