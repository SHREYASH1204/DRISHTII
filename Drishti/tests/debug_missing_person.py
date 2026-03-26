"""
debug_missing_person.py  -- ASCII-safe, handles large images
"""
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import cv2
import numpy as np
import face_recognition
import requests
import firebase_admin
from firebase_admin import credentials, firestore

VIDEO_FILE  = "video.mp4"
SAMPLE_FRAMES = 10
UPSAMPLE    = 1          # using resize-first approach, so keep this at 1
TOLERANCE   = 0.60
MAX_DIM     = 800        # resize reference images to max 800px side before detection

# ── Firebase init ─────────────────────────────────────────────────────────────
if not firebase_admin._apps:
    cred = credentials.Certificate('firebase-service-account.json')
    firebase_admin.initialize_app(cred)
db = firestore.client()

def resize_for_detection(img_rgb, max_dim=MAX_DIM):
    """Resize image so largest dimension = max_dim (HOG works best on ~500-800px)."""
    h, w = img_rgb.shape[:2]
    scale = max_dim / max(h, w)
    if scale >= 1.0:
        return img_rgb, 1.0
    new_w, new_h = int(w * scale), int(h * scale)
    resized = cv2.resize(img_rgb, (new_w, new_h))
    return resized, scale

# ── Step 1: load + encode missing persons ────────────────────────────────────
print("\n" + "="*60)
print("STEP 1 -- Loading missing persons from Firebase")
print("="*60)

docs = list(db.collection('missing_persons').stream())
print(f"  Total docs: {len(docs)}")

persons = []
for doc in docs:
    data = doc.to_dict()
    name      = data.get('name', '(unnamed)')
    image_url = data.get('imageUrl', '')
    found     = data.get('found', '???')
    print(f"\n  [{doc.id}]  name={name}  found={found}")
    print(f"    imageUrl: {image_url[:90]}...")

    if not image_url:
        print("    SKIP -- no imageUrl")
        continue

    # Download
    try:
        resp = requests.get(image_url, timeout=10)
        if resp.status_code != 200:
            print(f"    FAIL -- HTTP {resp.status_code}")
            continue
        arr    = np.frombuffer(resp.content, np.uint8)
        bgr    = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if bgr is None:
            print("    FAIL -- could not decode image")
            continue
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        print(f"    Downloaded: {bgr.shape[1]}x{bgr.shape[0]} px", end="")
    except Exception as e:
        print(f"    FAIL -- {e}")
        continue

    # Resize to sane size for HOG
    small, scale = resize_for_detection(rgb)
    print(f"  -> resized to {small.shape[1]}x{small.shape[0]} (scale={scale:.2f})")

    # Detect faces at multiple upsample levels
    enc = None
    for ups in [1, 2, 3]:
        locs = face_recognition.face_locations(small, number_of_times_to_upsample=ups, model='hog')
        print(f"    HOG upsample={ups}: {len(locs)} face(s)")
        if locs:
            encs_list = face_recognition.face_encodings(small, locs)
            if encs_list:
                enc = encs_list[0]
                print(f"    OK -- encoded at upsample={ups}")
                break

    if enc is None:
        print("    WARN -- no face found in reference photo (person cannot be matched)")

    persons.append({'name': name, 'doc_id': doc.id, 'encoding': enc})

encodable = [p for p in persons if p['encoding'] is not None]
print(f"\n  Encoded: {len(encodable)}/{len(persons)} persons")

# ── Step 2: sample frames from video ─────────────────────────────────────────
print("\n" + "="*60)
print(f"STEP 2 -- Sampling {SAMPLE_FRAMES} frames from {VIDEO_FILE}")
print("="*60)

cap = cv2.VideoCapture(VIDEO_FILE)
if not cap.isOpened():
    print(f"  FAIL -- cannot open {VIDEO_FILE}")
    exit(1)

total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
fps          = cap.get(cv2.CAP_PROP_FPS) or 30
print(f"  Total frames: {total_frames}  FPS: {fps:.1f}")

step = max(1, total_frames // SAMPLE_FRAMES)
all_video_faces = []

for i in range(SAMPLE_FRAMES):
    idx = i * step
    cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
    ret, frame = cap.read()
    if not ret:
        continue
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    small, _ = resize_for_detection(rgb, max_dim=800)
    locs = face_recognition.face_locations(small, number_of_times_to_upsample=2, model='hog')
    encs = face_recognition.face_encodings(small, locs) if locs else []
    t = idx / fps
    print(f"  Frame {idx:5d} (t={t:5.1f}s): {len(locs)} face(s), {len(encs)} encoded")
    for enc in encs:
        all_video_faces.append((idx, enc))

cap.release()
print(f"\n  Total face instances across all sampled frames: {len(all_video_faces)}")

# ── Step 3: distance matrix ───────────────────────────────────────────────────
print("\n" + "="*60)
print("STEP 3 -- Distance matrix  (threshold = {:.2f})".format(TOLERANCE))
print("="*60)

if not all_video_faces:
    print("  PROBLEM: NO faces detected in video!")
    print("  Possible reasons:")
    print("    - Video frames contain very small or blurry faces")
    print("    - Try increasing upsample or using a different video frame range")
elif not encodable:
    print("  PROBLEM: NO persons encoded from Firebase photos!")
else:
    for p in encodable:
        known = p['encoding']
        best_dist, best_frame = 999.0, -1
        for frame_idx, venc in all_video_faces:
            d = float(face_recognition.face_distance([venc], known)[0])
            if d < best_dist:
                best_dist, best_frame = d, frame_idx
        status = "MATCH" if best_dist <= TOLERANCE else "no match"
        print(f"  [{status:8s}]  '{p['name']}'  best_dist={best_dist:.4f}  "
              f"closest_frame={best_frame}  (threshold={TOLERANCE})")

print("\n" + "="*60)
print("DONE")
print("="*60)
