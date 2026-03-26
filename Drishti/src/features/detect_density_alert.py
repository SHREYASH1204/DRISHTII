"""
detect_density_alert.py — Real-time Crowd Density & Stampede Alert System
=========================================================================
Multi-camera edition: runs one CameraWorker thread per CCTV source.
Each camera has its own MOG2 model, density history, and alert counters.
All cameras share a single AlertManager for email / Firebase / DB / sound.

Usage examples
--------------
# Two video files with labels:
python detect_density_alert.py --video gate=dadar 1.mp4 --video platform="dadar 2.mp4" --visualize

# Two live cameras (webcam index / RTSP URL):
python detect_density_alert.py --camera cam_A=0 --camera cam_B=rtsp://192.168.1.10/stream

# Backward-compatible single source:
python detect_density_alert.py --video "dadar 1.mp4" --visualize

Press ESC (with --visualize) or Ctrl+C to stop all cameras.
"""

import cv2
import numpy as np
import argparse
import threading
import time
import os
import datetime
import json
import sqlite3
import smtplib
import subprocess
import winsound
from collections import deque
from email.message import EmailMessage
from dotenv import load_dotenv

# Load local environment variables from .env
load_dotenv()

# ---------------------------------------------------------------------------
# Tunable constants (original logic)
# ---------------------------------------------------------------------------
R_MEAN = 60
Z_THRESH = 3.5
PERSISTENT_THRESH = 0.18
PERSISTENT_FRAMES = 45
ALERT_NOTIFICATION_SECONDS = 2
YELLOW_ALERT_NOTIFICATION_SECONDS = 3
VIDEO_CLIP_DURATION = 5
ACCEL_WINDOW = 15
ACCEL_THRESH = 0.001

MOG2_HISTORY = 500
MOG2_VAR_THRESH = 36
MOG2_DETECT_SHADOW = True

# ---------------------------------------------------------------------------
# Offline / notification settings
# ---------------------------------------------------------------------------
ENABLE_SOUND_ALERTS          = True
ENABLE_SYSTEM_NOTIFICATIONS  = True
ENABLE_FILE_LOGGING          = True
ENABLE_MOBILE_ALERTS         = True
MOBILE_ALERT_COOLDOWN        = 30

LOCAL_DB_FILE         = "offline_mobile_alerts.db"
LOCATION_CONFIG_FILE  = "location_config.json"

SENDER    = os.getenv('EMAIL_SENDER', 'shreyashgupta781@gmail.com')
PASSWORD  = os.getenv('EMAIL_PASSWORD', '')
RECIPIENT = os.getenv('EMAIL_RECIPIENT', 'shreyashgupta401@gmail.com')

# ---------------------------------------------------------------------------
# Firebase / background-sync (optional)
# ---------------------------------------------------------------------------
try:
    from src.features.firebase_alert_sender import FirebaseAlertSender
except ImportError:
    try:
        from firebase_alert_sender import FirebaseAlertSender
    except Exception:
        FirebaseAlertSender = None

if FirebaseAlertSender is not None:
    firebase_sender    = FirebaseAlertSender()
    FIREBASE_AVAILABLE = firebase_sender.db is not None
else:
    firebase_sender    = None
    FIREBASE_AVAILABLE = False

try:
    from background_sync_service import start_background_sync, stop_background_sync
    BACKGROUND_SYNC_AVAILABLE = True
except ImportError:
    BACKGROUND_SYNC_AVAILABLE = False

try:
    from src.features.proximity_alert_sender import send_proximity_alert
except ImportError:
    try:
        from proximity_alert_sender import send_proximity_alert
    except ImportError:
        send_proximity_alert = None


# ===========================================================================
# Notification helpers (unchanged from single-camera version)
# ===========================================================================

def play_alert_sound(alert_type="RED"):
    if not ENABLE_SOUND_ALERTS:
        return
    try:
        if alert_type == "RED":
            for _ in range(3):
                winsound.Beep(1000, 400)
                time.sleep(0.05)
            winsound.Beep(1200, 600)
        else:
            winsound.Beep(800, 300)
            time.sleep(0.1)
            winsound.Beep(850, 300)
    except Exception:
        pass


def show_system_notification(alert_type, message):
    if not ENABLE_SYSTEM_NOTIFICATIONS:
        return
    titles = {
        "RED":    "🚨 EMERGENCY: Stampede Risk Detected!",
        "YELLOW": "🟡 WARNING: High Crowd Density — Alert Volunteers!",
    }
    title      = titles.get(alert_type, "⚠️ Crowd Alert")
    safe_msg   = message.replace('"', '\\"').replace("'", "''").replace("\n", " | ")
    safe_title = title.replace('"', '\\"').replace("'", "''")
    try:
        ps = f'''
        [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
        $template = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)
        $textNodes = $template.GetElementsByTagName("text")
        $textNodes.Item(0).AppendChild($template.CreateTextNode("{safe_title}")) | Out-Null
        $textNodes.Item(1).AppendChild($template.CreateTextNode("{safe_msg[:120]}")) | Out-Null
        $toast = [Windows.UI.Notifications.ToastNotification]::new($template)
        $notifier = [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier("Stampede Monitor")
        $notifier.Show($toast)
        '''
        subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-Command", ps],
                       capture_output=True, timeout=5, check=False)
    except Exception:
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, message[:500], title, 0x30)
        except Exception:
            print(f"\n{'='*60}\n🔔 {title}\n{message}\n{'='*60}\n")


def send_alert_email(image_path, message_text, alert_type="RED"):
    msg = EmailMessage()
    msg['Subject'] = f'URGENT: {alert_type} CROWD DENSITY ALERT!'
    msg['From']    = SENDER
    msg['To']      = RECIPIENT
    msg.set_content(message_text)
    if os.path.exists(image_path):
        with open(image_path, 'rb') as f:
            img_data = f.read()
        subtype = 'mp4' if image_path.endswith('.mp4') else 'jpeg'
        msg.add_attachment(img_data, maintype='image', subtype=subtype,
                           filename=os.path.basename(image_path))
    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login(SENDER, PASSWORD)
            smtp.send_message(msg)
        print(f"[EMAIL] {alert_type} ALERT SENT to {RECIPIENT}")
    except Exception as e:
        print(f"[EMAIL ERROR] {e}")


def init_local_database():
    if not ENABLE_MOBILE_ALERTS:
        return
    try:
        conn   = sqlite3.connect(LOCAL_DB_FILE)
        cursor = conn.cursor()
        cursor.execute('''CREATE TABLE IF NOT EXISTS mobile_alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            alert_type TEXT NOT NULL, timestamp TEXT NOT NULL,
            video_path TEXT NOT NULL, video_data BLOB,
            message TEXT NOT NULL, location_name TEXT,
            lat REAL, lng REAL, synced INTEGER DEFAULT 0,
            created_at TEXT NOT NULL)''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS firebase_cache (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            alert_id INTEGER, firebase_data TEXT NOT NULL,
            synced INTEGER DEFAULT 0, created_at TEXT NOT NULL,
            FOREIGN KEY (alert_id) REFERENCES mobile_alerts (id))''')
        conn.commit()
        conn.close()
        print(f"[DATABASE] Local DB initialised: {LOCAL_DB_FILE}")
    except Exception as e:
        print(f"[ERROR] DB init: {e}")


def store_mobile_alert(video_path, message_text, alert_type, location=None):
    if not ENABLE_MOBILE_ALERTS:
        return
    try:
        conn   = sqlite3.connect(LOCAL_DB_FILE)
        cursor = conn.cursor()
        video_data = None
        if os.path.exists(video_path):
            with open(video_path, 'rb') as f:
                video_data = f.read()
        now = datetime.datetime.now().isoformat()
        cursor.execute('''INSERT INTO mobile_alerts
            (alert_type, timestamp, video_path, video_data, message,
             location_name, lat, lng, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (alert_type, now, video_path, video_data, message_text,
             location.get('name') if location else 'Unknown',
             location.get('lat') if location else None,
             location.get('lng') if location else None, now))
        alert_id = cursor.lastrowid
        firebase_data = json.dumps({
            "alert_type": alert_type, "timestamp": now,
            "message": message_text, "video_path": video_path,
            "offline_mode": True, "alert_id": alert_id
        })
        cursor.execute('''INSERT INTO firebase_cache (alert_id, firebase_data, created_at)
            VALUES (?, ?, ?)''', (alert_id, firebase_data, now))
        conn.commit()
        conn.close()
        print(f"[MOBILE] Alert stored locally (ID: {alert_id})")
        if FIREBASE_AVAILABLE and firebase_sender is not None:
            try:
                firebase_sender.send_alert_to_firebase(
                    alert_type, video_path, now, "direct_sync", message_text,
                    location.get('lat') if location else None,
                    location.get('lng') if location else None,
                    location.get('name') if location else None)
            except Exception as e:
                print(f"[FIREBASE] Direct sync error: {e}")
    except Exception as e:
        print(f"[ERROR] store_mobile_alert: {e}")


def log_offline_alert(alert_type, video_filename, timestamp_sec):
    if not ENABLE_FILE_LOGGING:
        return
    try:
        log_file = "offline_alerts.json"
        alerts   = []
        if os.path.exists(log_file):
            with open(log_file, 'r') as f:
                alerts = json.load(f)
        alerts.append({
            "timestamp":       datetime.datetime.now().isoformat(),
            "alert_type":      alert_type,
            "video_file":      video_filename,
            "video_timestamp": timestamp_sec,
        })
        with open(log_file, 'w') as f:
            json.dump(alerts, f, indent=2)
    except Exception as e:
        print(f"[LOG WARNING] {e}")


def record_emergency_video(frames_buffer, output_path, fps):
    if not frames_buffer:
        return False
    h, w = frames_buffer[0].shape[:2]
    out  = cv2.VideoWriter(output_path, cv2.VideoWriter_fourcc(*'mp4v'),
                           fps, (w, h))
    for frm in frames_buffer:
        out.write(frm)
    out.release()
    return True


# ---------------------------------------------------------------------------
# Location helpers  +  IP Webcam GPS auto-fetch
# ---------------------------------------------------------------------------

def get_default_location():
    return {'name': "Dadar Station", 'lat': 19.0176, 'lng': 72.8426}


def load_location_config():
    try:
        if os.path.exists(LOCATION_CONFIG_FILE):
            with open(LOCATION_CONFIG_FILE) as f:
                return json.load(f)
        default = {"default_location": get_default_location()}
        with open(LOCATION_CONFIG_FILE, 'w') as f:
            json.dump(default, f, indent=2)
        return default
    except Exception:
        return {"default_location": get_default_location()}


def save_location_config(cfg):
    """Write updated config back to disk (thread-safe via GIL for small writes)."""
    try:
        with open(LOCATION_CONFIG_FILE, 'w') as f:
            json.dump(cfg, f, indent=2)
    except Exception as e:
        print(f"[LOC] Could not save location_config.json: {e}")


def _extract_ipwebcam_base(source):
    """
    If source looks like an IP Webcam stream URL (http://...:PORT/video or
    http://...:PORT/mjpeg etc.), return 'http://ip:PORT'.
    Returns None for local files, integer webcam indices, RTSP, etc.
    """
    if not isinstance(source, str):
        return None
    s = source.strip().lower()
    if not s.startswith('http://') and not s.startswith('https://'):
        return None
    # Strip path → keep scheme + host + port
    try:
        from urllib.parse import urlparse
        p = urlparse(source)
        port = p.port or 8080
        return f"{p.scheme}://{p.hostname}:{port}"
    except Exception:
        return None


def fetch_ipwebcam_gps(base_url, timeout=3):
    """
    Call IP Webcam's  GET /geo  endpoint.
    Returns (lat, lng, accuracy) or (None, None, None) on failure.

    IP Webcam /geo response:
        {"lat":19.017,"lng":72.842,"accuracy":10.5,"provider":"gps"}
    """
    try:
        import requests as req_lib
        r = req_lib.get(f"{base_url}/geo", timeout=timeout)
        if r.status_code == 200:
            data = r.json()
            lat = data.get('lat') or data.get('latitude')
            lng = data.get('lng') or data.get('longitude') or data.get('lon')
            acc = data.get('accuracy', '?')
            if lat is not None and lng is not None:
                return float(lat), float(lng), acc
    except Exception:
        pass
    return None, None, None


# In-memory cache:  cam_id → {'lat', 'lng', 'name', 'fetched_at'}
_gps_cache = {}
GPS_CACHE_TTL = 120   # re-fetch every 2 minutes

def get_camera_location(cam_id, source=None):
    """
    Return {'name', 'lat', 'lng'} for a camera.
    Resolution order:
      1. In-memory cache (fresh within GPS_CACHE_TTL seconds)
      2. IP Webcam /geo  (if source is an http:// URL)
      3. camera_locations in location_config.json
      4. default_location in location_config.json
    """
    now = time.time()
    cached = _gps_cache.get(cam_id)
    if cached and (now - cached.get('fetched_at', 0)) < GPS_CACHE_TTL:
        return cached

    # ── 1. Try IP Webcam /geo ──────────────────────────────────────────
    base = _extract_ipwebcam_base(source) if source else None
    if base:
        lat, lng, acc = fetch_ipwebcam_gps(base)
        if lat is not None:
            loc = {'name': f"{cam_id} (IP Webcam GPS)", 'lat': lat, 'lng': lng}
            _gps_cache[cam_id] = {**loc, 'fetched_at': now}
            print(f"[LOC] {cam_id}: GPS from IP Webcam — "
                  f"lat={lat:.5f} lng={lng:.5f} acc={acc}m")
            # Persist to location_config.json for dashboard fallback
            cfg = load_location_config()
            cfg.setdefault('camera_locations', {})[cam_id] = {
                'name': loc['name'], 'lat': lat, 'lng': lng,
            }
            save_location_config(cfg)
            return loc
        else:
            print(f"[LOC] {cam_id}: IP Webcam /geo returned no fix "
                  f"(no GPS lock yet or endpoint not available)")

    # ── 2. Saved camera_locations in JSON ─────────────────────────────
    cfg = load_location_config()
    cam_locs = cfg.get('camera_locations', {})
    loc_entry = cam_locs.get(cam_id) or cam_locs.get(cam_id.replace('_', ''))
    if loc_entry and isinstance(loc_entry, dict):
        loc = {
            'name': loc_entry.get('name', cam_id),
            'lat':  loc_entry.get('lat'),
            'lng':  loc_entry.get('lng'),
        }
        _gps_cache[cam_id] = {**loc, 'fetched_at': now}
        return loc

    # ── 3. Default venue location ──────────────────────────────────────
    default = cfg.get('default_location', get_default_location())
    return {'name': default.get('name', cam_id),
            'lat':  default.get('lat'),
            'lng':  default.get('lng')}



def parse_roi(roi_str, frame_shape):
    if roi_str:
        x, y, w, h = map(int, roi_str.split(','))
        return x, y, w, h
    return 0, 0, frame_shape[1], frame_shape[0]


# ===========================================================================
# AlertManager — thread-safe wrapper around all alert channels
# ===========================================================================

class AlertManager:
    """Serialises alert dispatch across multiple camera threads."""

    def __init__(self, location):
        self._lock    = threading.Lock()
        self.location = location

    def send_bundle(self, cam_id, alert_type, frames_buffer, fps,
                    timestamp_sec, video_source, density):
        """Called from any CameraWorker thread — fully thread-safe."""
        with self._lock:
            ts_str   = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            vid_name = f"{alert_type.lower()}_alert_{cam_id}_{ts_str}.mp4"
            msg      = (f"[{alert_type} ALERT] Camera: {cam_id}\n"
                        f"Crowd Density: {density*100:.1f}%\n"
                        f"Detected at {timestamp_sec:.1f}s in '{video_source}'.\n"
                        f"Immediate action required for {alert_type} level risk.")

            # Resolve per-camera GPS location for heatmap + proximity alerts
            cam_loc = get_camera_location(cam_id)

            print(f"\n{'='*60}")
            print(f"  🚨 [{cam_id}] {alert_type} ALERT — Density: {density*100:.1f}%")
            print(f"  Time: {timestamp_sec:.1f}s | Source: {video_source}")
            print(f"  Location: {cam_loc.get('name')} ({cam_loc.get('lat')}, {cam_loc.get('lng')})")
            print(f"{'='*60}\n")

            threading.Thread(
                target=play_alert_sound, args=(alert_type,), daemon=True
            ).start()
            threading.Thread(
                target=show_system_notification, args=(alert_type, msg), daemon=True
            ).start()

            if record_emergency_video(list(frames_buffer), vid_name, fps):
                log_offline_alert(alert_type, vid_name, timestamp_sec)
                store_mobile_alert(vid_name, msg, alert_type, cam_loc)
                if alert_type == "RED":
                    threading.Thread(
                        target=send_alert_email,
                        args=(vid_name, msg, alert_type), daemon=True
                    ).start()
                print(f"[VIDEO] Alert clip saved: {vid_name}")
            else:
                print(f"[ERROR] [{cam_id}] Failed to record alert video")

            # ── Proximity alert: notify nearby people via Firebase + SMS ──
            if alert_type in ("RED", "ORANGE") and send_proximity_alert is not None:
                send_proximity_alert(
                    alert_type    = alert_type,
                    lat           = cam_loc.get('lat'),
                    lng           = cam_loc.get('lng'),
                    location_name = cam_loc.get('name', cam_id),
                    cam_id        = cam_id,
                )
                print(f"[PROXIMITY] Alert dispatched for {alert_type} at {cam_loc.get('name')}")




# ===========================================================================
# CameraWorker — one instance per CCTV source
# ===========================================================================

class CameraWorker:
    """Runs crowd-density detection for a single video source in a thread."""

    # Tile size for visualization grid
    TILE_W = 640
    TILE_H = 360

    def __init__(self, cam_id, source, alert_manager,
                 roi_str=None, visualize=False):
        self.cam_id        = cam_id
        self.source        = source
        self.alert_mgr     = alert_manager
        self.roi_str       = roi_str
        self.visualize     = visualize

        self._stop_event   = threading.Event()
        self._thread       = threading.Thread(
            target=self._run, name=f"cam-{cam_id}", daemon=True)

        # Latest annotated frame (used by display thread)
        self._frame_lock   = threading.Lock()
        self._latest_frame = None

        # Per-camera alert state (original timing/state machine behavior)
        self.persistent_counter = 0
        self.alert_active = False
        self.alert_start_time = None
        self.email_sent = False
        self.yellow_alert_active = False
        self.yellow_alert_start_time = None
        self.yellow_email_sent = False

    # ------------------------------------------------------------------
    # Thread control
    # ------------------------------------------------------------------
    def start(self):
        self._thread.start()

    def stop(self):
        self._stop_event.set()

    def join(self, timeout=5):
        self._thread.join(timeout=timeout)

    def get_latest_frame(self):
        with self._frame_lock:
            return (self._latest_frame.copy()
                    if self._latest_frame is not None else None)

    # ------------------------------------------------------------------
    # Main loop (runs in its own thread)
    # ------------------------------------------------------------------
    def _run(self):
        # Open source
        if isinstance(self.source, str) and self.source.isdigit():
            cap_src = int(self.source)
        elif isinstance(self.source, int):
            cap_src = self.source
        else:
            cap_src = self.source

        cap = cv2.VideoCapture(cap_src)
        if not cap.isOpened():
            print(f"[{self.cam_id}] ERROR: Could not open source: {self.source}")
            return

        ret, frame = cap.read()
        if not ret:
            print(f"[{self.cam_id}] ERROR: Failed to read first frame.")
            cap.release()
            return

        roi_x, roi_y, roi_w, roi_h = parse_roi(self.roi_str, frame.shape)
        fps = cap.get(cv2.CAP_PROP_FPS)
        if fps <= 0:
            fps = 30

        video_source_name = (os.path.basename(self.source)
                             if isinstance(self.source, str)
                             else f"camera_{self.source}")

        fgbg = cv2.createBackgroundSubtractorMOG2(
            history=MOG2_HISTORY,
            varThreshold=MOG2_VAR_THRESH,
            detectShadows=MOG2_DETECT_SHADOW)

        dens_rolling = deque(maxlen=R_MEAN)
        densities = []
        crit_density_hist = deque(maxlen=ACCEL_WINDOW * 2)
        frames_buffer = deque(maxlen=int(fps * VIDEO_CLIP_DURATION))
        frame_count = 0

        print(f"[{self.cam_id}] ✅ Started — source: {video_source_name} @ {fps:.0f}fps")

        is_video_file = isinstance(self.source, str) and (self.source.endswith('.mp4') or self.source.endswith('.avi'))
        import time

        while not self._stop_event.is_set():
            loop_start = time.time()
            ret, frame = cap.read()
            if not ret:
                print(f"[{self.cam_id}] Stream ended organically (reached EOF).")
                break

            frame_count   += 1
            timestamp_sec  = frame_count / fps

            roi_frame = frame[roi_y: roi_y + roi_h, roi_x: roi_x + roi_w]
            frames_buffer.append(roi_frame.copy())

            fgmask = fgbg.apply(roi_frame)
            fgmask = cv2.medianBlur(fgmask, 5)
            density = np.count_nonzero(fgmask > 127) / max(1, roi_w * roi_h)
            densities.append(density)
            dens_rolling.append(density)

            # Zone-based analysis (original logic)
            zone_size = 100
            zones_x = max(1, roi_w // zone_size)
            zones_y = max(1, roi_h // zone_size)
            zone_densities = []
            for i in range(zones_y):
                for j in range(zones_x):
                    y1, y2 = i * zone_size, min((i + 1) * zone_size, roi_h)
                    x1, x2 = j * zone_size, min((j + 1) * zone_size, roi_w)
                    zone_mask = fgmask[y1:y2, x1:x2]
                    zone_density = np.count_nonzero(zone_mask > 127) / max(1, (zone_mask.shape[0] * zone_mask.shape[1]))
                    zone_densities.append(zone_density)

            # Critical center zone
            if zones_y >= 3 and zones_x >= 3:
                critical_idx = 1 * zones_x + 1
            elif zones_y > 1 and zones_x > 1:
                critical_idx = (zones_y // 2) * zones_x + (zones_x // 2)
            else:
                critical_idx = 0
            critical_idx = min(critical_idx, len(zone_densities) - 1)
            critical_density = float(zone_densities[critical_idx])
            crit_density_hist.append(critical_density)

            # Critical acceleration
            crit_accel = 0.0
            if len(crit_density_hist) > ACCEL_WINDOW + 2:
                prev_w = list(crit_density_hist)[-(ACCEL_WINDOW+2):-2]
                curr_w = list(crit_density_hist)[-ACCEL_WINDOW:]
                d1, d2 = np.diff(prev_w), np.diff(curr_w)
                crit_accel = float(np.mean(d2) - np.mean(d1))

            max_zone_density = float(np.max(zone_densities)) if zone_densities else 0.0
            crowded_zones = sum(1 for d in zone_densities if d > 0.15)

            # RED alerts
            spike_alert = False
            if len(dens_rolling) == R_MEAN:
                mu = np.mean(dens_rolling)
                sigma = np.std(dens_rolling)
                z = (density - mu) / sigma if sigma > 0 else 0
                if z > Z_THRESH and crowded_zones >= 3:
                    spike_alert = True

            sustain_alert = False
            if density > PERSISTENT_THRESH and crowded_zones >= 4 and max_zone_density > 0.25:
                self.persistent_counter += 1
            else:
                self.persistent_counter = 0
            if self.persistent_counter >= PERSISTENT_FRAMES:
                sustain_alert = True

            critical_alert = critical_density > 0.22

            # YELLOW alerts
            accel_alert = False
            accel = 0.0
            if len(densities) > ACCEL_WINDOW + 2:
                prev_window = densities[-(ACCEL_WINDOW+2):-2]
                curr_window = densities[-ACCEL_WINDOW:]
                d1, d2 = np.diff(prev_window), np.diff(curr_window)
                accel = float(np.mean(d2) - np.mean(d1))
                if accel > ACCEL_THRESH and crowded_zones >= 2:
                    accel_alert = True
            critical_yellow_alert = crit_accel > 0.01 and critical_density > 0.13

            alert = spike_alert or sustain_alert or critical_alert
            if alert:
                self.yellow_alert_active = False
                self.yellow_alert_start_time = None
                self.yellow_email_sent = False

                if not self.alert_active:
                    self.alert_active = True
                    self.alert_start_time = timestamp_sec
                    self.email_sent = False
                elif self.alert_active and (not self.email_sent) and self.alert_start_time and \
                        ((timestamp_sec - self.alert_start_time) >= ALERT_NOTIFICATION_SECONDS):
                    self.alert_mgr.send_bundle(
                        self.cam_id, "RED", frames_buffer, fps,
                        timestamp_sec, video_source_name, density
                    )
                    self.email_sent = True
            else:
                self.alert_active = False
                self.alert_start_time = None
                self.email_sent = False

                if accel_alert or critical_yellow_alert:
                    if not self.yellow_alert_active:
                        self.yellow_alert_active = True
                        self.yellow_alert_start_time = timestamp_sec
                        self.yellow_email_sent = False
                    elif self.yellow_alert_active and (not self.yellow_email_sent) and self.yellow_alert_start_time and \
                            ((timestamp_sec - self.yellow_alert_start_time) >= YELLOW_ALERT_NOTIFICATION_SECONDS):
                        self.alert_mgr.send_bundle(
                            self.cam_id, "YELLOW", frames_buffer, fps,
                            timestamp_sec, video_source_name, density
                        )
                        self.yellow_email_sent = True
                else:
                    self.yellow_alert_active = False
                    self.yellow_alert_start_time = None
                    self.yellow_email_sent = False

            # Console status every 30 frames
            if frame_count % 30 == 0:
                tier = "RED" if self.alert_active else "YELLOW" if self.yellow_alert_active else "GREEN"
                print(f"[{self.cam_id}][t={timestamp_sec:6.1f}s] "
                      f"Density={density*100:5.1f}% | {tier:6s} | "
                      f"crowded_zones={crowded_zones} | "
                      f"persist={self.persistent_counter} | accel={accel:.5f}")

            # Build annotated tile for visualization
            if self.visualize:
                vis = roi_frame.copy()
                fgmask_colour = cv2.cvtColor(fgmask, cv2.COLOR_GRAY2BGR)
                vis = cv2.addWeighted(vis, 0.7, fgmask_colour, 0.3, 0)

                tier = "RED" if self.alert_active else "YELLOW" if self.yellow_alert_active else "GREEN"
                color = ((0, 0, 255) if tier == "RED"
                         else (0, 220, 255) if tier == "YELLOW"
                         else (0, 255, 0))

                # Camera label banner at top
                cv2.rectangle(vis, (0, 0), (vis.shape[1], 50), (30, 30, 30), -1)
                cv2.putText(vis, f"[{self.cam_id}]  {density*100:.1f}%  [{tier}]",
                            (8, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.85, color, 2)
                cv2.putText(vis, f"Crowded:{crowded_zones} Persist:{self.persistent_counter}",
                            (8, vis.shape[0] - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (180, 180, 180), 1)

                # Resize to standard tile
                tile = cv2.resize(vis, (self.TILE_W, self.TILE_H))

                with self._frame_lock:
                    self._latest_frame = tile

            if is_video_file:
                elapsed = time.time() - loop_start
                delay = (1.0 / fps) - elapsed
                if delay > 0:
                    time.sleep(delay)

        cap.release()
        print(f"[{self.cam_id}] ⏹️  Worker stopped.")


# ===========================================================================
# CLI parsing helpers
# ===========================================================================

def parse_source_arg(arg):
    """
    Parse 'label=source' or plain 'source'.
    Returns (label, source_string).
    """
    if '=' in arg:
        label, _, src = arg.partition('=')
        return label.strip(), src.strip()
    return None, arg.strip()


def build_sources(video_args, camera_args):
    """
    Returns list of (cam_id, source) tuples.
    Falls back to cam0, cam1, … when no label is supplied.
    """
    sources = []
    idx     = 0
    for arg in (video_args or []):
        label, src = parse_source_arg(arg)
        if label is None:
            label = f"cam{idx}"
        sources.append((label, src))
        idx += 1
    for arg in (camera_args or []):
        label, src = parse_source_arg(arg)
        if label is None:
            label = f"cam{idx}"
        # Convert numeric string to int for webcam index
        if src.isdigit():
            src = int(src)
        sources.append((label, src))
        idx += 1
    return sources


# ===========================================================================
# Visualization grid (runs in main thread)
# ===========================================================================

def compute_grid(n):
    """Return (rows, cols) for displaying n tiles."""
    if n == 1:
        return 1, 1
    cols = int(np.ceil(np.sqrt(n)))
    rows = int(np.ceil(n / cols))
    return rows, cols


def build_grid(workers, rows, cols, tile_w, tile_h):
    blank = np.zeros((tile_h, tile_w, 3), dtype=np.uint8)
    grid_rows = []
    w_iter    = iter(workers)
    for _ in range(rows):
        row_tiles = []
        for _ in range(cols):
            w = next(w_iter, None)
            frame = (w.get_latest_frame() if w is not None else None)
            row_tiles.append(frame if frame is not None else blank)
        grid_rows.append(np.hstack(row_tiles))
    return np.vstack(grid_rows)


# ===========================================================================
# Main
# ===========================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Multi-Camera Crowd Density & Stampede Alert System")
    parser.add_argument(
        '--video', action='append', metavar='[label=]path',
        help="Video file source. Use 'label=path' to name the camera. Repeatable.")
    parser.add_argument(
        '--camera', action='append', metavar='[label=]index_or_url',
        help="Camera source (index or RTSP URL). Repeatable.")
    parser.add_argument('--roi', type=str, default=None,
                        help="Region of interest as x,y,w,h (applied to all cameras)")
    parser.add_argument('--visualize', action='store_true',
                        help="Show live tiled video window")
    parser.add_argument('--web_stream', action='store_true',
                        help="Start MJPEG stream on port 5001")
    args = parser.parse_args()

    sources = build_sources(args.video, args.camera)

    if not sources:
        parser.error("Specify at least one --video or --camera source.")

    # ------------------------------------------------------------------
    # Startup
    # ------------------------------------------------------------------
    if ENABLE_MOBILE_ALERTS:
        init_local_database()

    if BACKGROUND_SYNC_AVAILABLE and FIREBASE_AVAILABLE:
        try:
            start_background_sync()
            print("[BACKGROUND SYNC] Service started.")
        except Exception as e:
            print(f"[WARNING] Background sync: {e}")

    alert_mgr   = AlertManager(get_default_location())

    print(f"\n[SYSTEM] Multi-Camera Crowd Density Alert System ACTIVE")
    print(f"  - Cameras          : {len(sources)}")
    for cam_id, src in sources:
        print(f"      [{cam_id}] → {src}")
    print(f"  - Persistent dens. : {PERSISTENT_THRESH*100:.0f}%")
    print(f"  - Z-score thresh   : {Z_THRESH}")
    print(f"  - Sustain frames   : {PERSISTENT_FRAMES}")
    if args.visualize:
        print("  - Press ESC to quit\n")

    # ------------------------------------------------------------------
    # Create and start one worker per source
    # ------------------------------------------------------------------
    workers = []
    for cam_id, src in sources:
        w = CameraWorker(
            cam_id       = cam_id,
            source       = src,
            alert_manager= alert_mgr,
            roi_str      = args.roi,
            visualize    = args.visualize or args.web_stream,
        )
        workers.append(w)
        w.start()

    # ------------------------------------------------------------------
    # Visualisation loop (main thread — needed for cv2.imshow on Windows)
    # ------------------------------------------------------------------
    if args.visualize or args.web_stream:
        rows, cols = compute_grid(len(workers))
        tile_w, tile_h = CameraWorker.TILE_W, CameraWorker.TILE_H
        
        global_frame = None
        frame_lock = threading.Lock()
        
        if args.web_stream:
            from flask import Flask, Response
            from flask_cors import CORS
            web_app = Flask(__name__)
            CORS(web_app)
            @web_app.route('/video_feed')
            def video_feed():
                def generate():
                    while True:
                        with frame_lock:
                            frame = global_frame.copy() if global_frame is not None else None
                        
                        if frame is None:
                            import time
                            time.sleep(0.1)
                            continue
                            
                        ret, jpeg = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 60])
                        if ret:
                            yield (b'--frame\r\n'
                                   b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n')
                        import time
                        time.sleep(0.05)
                return Response(generate(), mimetype='multipart/x-mixed-replace; boundary=frame')
            threading.Thread(target=lambda: web_app.run(host='0.0.0.0', port=5001, debug=False, use_reloader=False), daemon=True).start()

        if args.visualize:
            win_name = "Multi-Camera Monitor"
            cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
            cv2.resizeWindow(win_name, tile_w * cols, tile_h * rows)

        try:
            import time
            while True:
                grid = build_grid(workers, rows, cols, tile_w, tile_h)
                
                if args.web_stream:
                    with frame_lock:
                        global_frame = grid.copy()

                if args.visualize:
                    cv2.imshow(win_name, grid)
                    key = cv2.waitKey(30) & 0xFF
                    if key == 27:   # ESC
                        print("\n[SYSTEM] ESC pressed — shutting down all cameras…")
                        break
                else:
                    time.sleep(0.05)
                    
                # Stop if every worker has finished naturally
                if all(not w._thread.is_alive() for w in workers):
                    break
        except KeyboardInterrupt:
            print("\n[SYSTEM] Ctrl+C — shutting down all cameras…")

        if args.visualize:
            cv2.destroyAllWindows()

    else:
        # No visualisation — just wait for Ctrl+C or all streams to finish
        try:
            while any(w._thread.is_alive() for w in workers):
                time.sleep(0.5)
        except KeyboardInterrupt:
            print("\n[SYSTEM] Ctrl+C — shutting down all cameras…")

    # ------------------------------------------------------------------
    # Graceful shutdown
    # ------------------------------------------------------------------
    for w in workers:
        w.stop()
    for w in workers:
        w.join(timeout=5)

    if BACKGROUND_SYNC_AVAILABLE and FIREBASE_AVAILABLE:
        try:
            stop_background_sync()
        except Exception:
            pass

    print("[SYSTEM] All cameras stopped. Goodbye.")


if __name__ == "__main__":
    main()