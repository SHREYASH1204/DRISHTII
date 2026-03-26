"""
proximity_alert_sender.py
=========================
Sends proximity-based emergency alerts when a RED alert (stampede, fire, crush)
is triggered. Works in two ways:

  1. Firebase push  — writes to 'proximity_alerts' Firestore collection.
     The Flutter app listens to this collection and shows a loud in-app
     emergency banner to users who are physically nearby (their GPS is
     stored in 'user_locations' collection, updated by the app every 30s).

  2. Twilio SMS     — sends a warning SMS to phone numbers registered in
     the 'emergency_contacts' Firestore collection, filtered by proximity.

Usage
-----
Called automatically from detect_density_alert.py when a RED alert fires.
Can also be run standalone for testing:

    python -X utf8 src/features/proximity_alert_sender.py --test

Configuration
-------------
Set your Twilio credentials in environment variables or below:
  TWILIO_SID    — Account SID from console.twilio.com
  TWILIO_TOKEN  — Auth token
  TWILIO_FROM   — Your Twilio phone number  (e.g. +12015551234)

If Twilio credentials are absent, only the Firebase push is sent.
"""

import os
import math
import time
import json
import threading
import firebase_admin
from firebase_admin import credentials, firestore
from dotenv import load_dotenv

# Load credentials from .env
load_dotenv()

# ──────────────────────────────────────────────────────────────────────────────
# Configuration
# ──────────────────────────────────────────────────────────────────────────────

TWILIO_SID           = os.getenv('TWILIO_SID')
TWILIO_TOKEN         = os.getenv('TWILIO_TOKEN')
TWILIO_MESSAGING_SID = os.getenv('TWILIO_MESSAGING_SID')

# How far (metres) to consider "nearby"
PROXIMITY_RADIUS_M = 500

# Cooldown per alert_type so we don't spam
_last_sent = {}
SEND_COOLDOWN_S = 60          # Don't re-send same type within 60 s

# ──────────────────────────────────────────────────────────────────────────────
# Firebase init (reuses existing app if already initialised)
# ──────────────────────────────────────────────────────────────────────────────

def _get_db():
    try:
        if not firebase_admin._apps:
            sa_path = 'firebase-service-account.json'
            if not os.path.exists(sa_path):
                return None
            cred = credentials.Certificate(sa_path)
            firebase_admin.initialize_app(cred)
        return firestore.client()
    except Exception as e:
        print(f"[PROXIMITY] Firebase init failed: {e}")
        return None

# ──────────────────────────────────────────────────────────────────────────────
# Haversine distance
# ──────────────────────────────────────────────────────────────────────────────

def haversine_m(lat1, lng1, lat2, lng2):
    """Return distance in metres between two lat/lng points."""
    R = 6_371_000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lng2 - lng1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlam/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

# ──────────────────────────────────────────────────────────────────────────────
# SMS via Twilio
# ──────────────────────────────────────────────────────────────────────────────

def _send_sms(to_number, body):
    """Send a single SMS via Twilio Messaging Service. Returns True on success."""
    if not (TWILIO_SID and TWILIO_TOKEN):
        print(f"[SMS] Skipping — TWILIO_TOKEN not set")
        return False
    try:
        from twilio.rest import Client
        client = Client(TWILIO_SID, TWILIO_TOKEN)
        msg = client.messages.create(
            body                = body,
            messaging_service_sid = TWILIO_MESSAGING_SID,
            to                  = to_number,
        )
        print(f"[SMS] ✅ Sent to {to_number} — SID: {msg.sid}  status: {msg.status}")
        return True
    except Exception as e:
        print(f"[SMS] ❌ Failed to send to {to_number}: {e}")
        return False


def _notify_nearby_users(db, alert_lat, alert_lng, sms_body, radius_m):
    """
    Query the 'users' Firestore collection — every person who signed up on
    the Flutter app. SMS those within radius_m of the alert.

    Each document in 'users' has:
        { uid, email, name, phone, lat, lng, updatedAt }
    """
    notified = 0
    skipped_no_phone = 0

    try:
        users = db.collection('users').stream()
        for doc in users:
            d     = doc.to_dict()
            phone = (d.get('phone') or '').strip()
            name  = d.get('name') or d.get('email') or doc.id
            ulat  = d.get('lat')
            ulng  = d.get('lng')

            if not phone:
                skipped_no_phone += 1
                continue

            # Proximity filter — if user has GPS, only SMS if within radius
            if ulat is not None and ulng is not None and \
               alert_lat is not None and alert_lng is not None:
                dist = haversine_m(alert_lat, alert_lng,
                                   float(ulat), float(ulng))
                if dist > radius_m:
                    print(f"[PROXIMITY] {name} ({phone}) — {dist:.0f}m away, skipping")
                    continue
                print(f"[PROXIMITY] {name} ({phone}) — {dist:.0f}m — SENDING SMS")
            else:
                # No GPS on record → send to everyone with a phone number
                print(f"[PROXIMITY] {name} ({phone}) — no GPS, sending SMS anyway")

            if _send_sms(phone, sms_body):
                notified += 1

        # Also SMS manually-added emergency_contacts (volunteers, staff)
        try:
            contacts = db.collection('emergency_contacts').stream()
            for doc in contacts:
                d     = doc.to_dict()
                phone = (d.get('phone') or '').strip()
                if not phone:
                    continue
                clat = d.get('lat')
                clng = d.get('lng')
                if clat and clng and alert_lat and alert_lng:
                    dist = haversine_m(alert_lat, alert_lng,
                                       float(clat), float(clng))
                    if dist > radius_m:
                        continue
                _send_sms(phone, sms_body)
                notified += 1
        except Exception:
            pass

        print(f"[PROXIMITY] SMS summary: {notified} sent, "
              f"{skipped_no_phone} skipped (no phone on record)")
        return notified

    except Exception as e:
        print(f"[PROXIMITY] User query error: {e}")
        return 0


# ──────────────────────────────────────────────────────────────────────────────
# Firebase push — app users near the incident see an in-app banner
# ──────────────────────────────────────────────────────────────────────────────

def _push_firebase_alert(db, alert_type, alert_lat, alert_lng,
                          location_name, message, radius_m, cam_id):
    """
    Write a document to 'proximity_alerts'. The Flutter app listens to this
    collection (ordered by timestamp desc, limit 1) and shows an emergency
    banner if the user is within radius_m of lat/lng.
    """
    try:
        doc = {
            'alert_type':    alert_type,          # 'RED' | 'YELLOW'
            'message':       message,
            'lat':           alert_lat,
            'lng':           alert_lng,
            'location_name': location_name,
            'radius_m':      radius_m,
            'camera_source': cam_id,
            'timestamp':     firestore.SERVER_TIMESTAMP,
            'active':        True,
        }
        ref = db.collection('proximity_alerts').add(doc)
        print(f"[PROXIMITY] Firebase proximity alert pushed: {ref[1].id}")
        return True
    except Exception as e:
        print(f"[PROXIMITY] Firebase push failed: {e}")
        return False

# ──────────────────────────────────────────────────────────────────────────────
# Main entry point (called from detect_density_alert.py)
# ──────────────────────────────────────────────────────────────────────────────

def send_proximity_alert(alert_type, lat, lng, location_name, cam_id,
                          custom_message=None, radius_m=PROXIMITY_RADIUS_M):
    """
    Send a proximity alert. This is non-blocking — runs in a daemon thread
    so it doesn't delay the main detection loop.
    """
    def _worker():
        now = time.time()
        key = f"{alert_type}_{cam_id}"
        if now - _last_sent.get(key, 0) < SEND_COOLDOWN_S:
            print(f"[PROXIMITY] Cooldown active for {key} — skipping")
            return
        _last_sent[key] = now

        # Build message
        type_emoji = {'RED': '🚨', 'YELLOW': '⚠️', 'ORANGE': '🟠'}.get(alert_type, '⚠️')
        type_label = {'RED': 'STAMPEDE / CRUSH EMERGENCY',
                      'ORANGE': 'FIRE / EVACUATION ALERT',
                      'YELLOW': 'HIGH CROWD DENSITY WARNING'}.get(alert_type, 'CROWD ALERT')

        msg = custom_message or (
            f"{type_emoji} DRISHTI EMERGENCY ALERT\n"
            f"{type_label}\n"
            f"Location: {location_name}\n"
            f"EVACUATE IMMEDIATELY. Move away from the crowd. "
            f"Follow volunteer instructions. Stay calm."
        )

        db = _get_db()
        if db is None:
            print("[PROXIMITY] No Firebase — skipping push")
        else:
            _push_firebase_alert(db, alert_type, lat, lng,
                                 location_name, msg, radius_m, cam_id)
            # SMS all registered app users (proximity-filtered if GPS available)
            threading.Thread(
                target=_notify_nearby_users,
                args=(db, lat, lng, msg, radius_m),
                daemon=False
            ).start()

    threading.Thread(target=_worker, daemon=False).start()


# ──────────────────────────────────────────────────────────────────────────────
# Standalone test
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--test', action='store_true')
    parser.add_argument('--type',  default='RED')
    parser.add_argument('--lat',   type=float, default=19.0176)
    parser.add_argument('--lng',   type=float, default=72.8426)
    parser.add_argument('--name',  default='Dadar Station — Gate A')
    parser.add_argument('--cam',   default='cam0')
    args = parser.parse_args()

    if args.test:
        print(f"[TEST] Sending {args.type} proximity alert at ({args.lat}, {args.lng})")
        send_proximity_alert(
            alert_type    = args.type,
            lat           = args.lat,
            lng           = args.lng,
            location_name = args.name,
            cam_id        = args.cam,
        )
        time.sleep(5)   # wait for daemon thread
        print("[TEST] Done.")
