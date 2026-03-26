import cv2
import numpy as np
import argparse
from collections import deque, defaultdict
import time
from ultralytics import YOLO
from firebase_alert_sender import firebase_sender
import datetime
import smtplib
from email.message import EmailMessage

# --- Alert settings ---
FPS_ESTIMATE = 30
FALL_FRAMES_PERSIST = 6  # less strict
FIGHT_PERSIST = 10        # Number of frames for a fight to persist
FIGHT_DIST_THRESH = 60    # px, stricter for real scenes
FIGHT_MOVEMENT_THRESH = 35  # Minimum kpt movement between frames
SENDER = 'shreyashgupta781@gmail.com'
PASSWORD = 'mhde bcky tqqm spig'
RECIPIENT = 'shreyashgupta401@gmail.com'

# --- Utilities for Alerts ---
def send_alert_email(image_path, message_text, alert_type="PERSON"):
    msg = EmailMessage()
    msg['Subject'] = f'URGENT: {alert_type} DETECTED!'
    msg['From'] = SENDER
    msg['To'] = RECIPIENT
    msg.set_content(message_text)
    with open(image_path, 'rb') as f:
        img_data = f.read()
    msg.add_attachment(img_data, maintype='image', subtype='jpeg', filename='alert.jpg')
    with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
        smtp.login(SENDER, PASSWORD)
        smtp.send_message(msg)
    print(f"[EMAIL] {alert_type} ALERT SENT: {image_path} to {RECIPIENT}")

# --- Helper Functions ---
def is_horizontal_pose(kpts):
    l_sh, r_sh = kpts[5], kpts[6]
    l_hip, r_hip = kpts[11], kpts[12]
    if min(l_sh[2], r_sh[2], l_hip[2], r_hip[2]) < 0.4:
        return False
    dx = r_sh[0] - l_sh[0] + r_hip[0] - l_hip[0]
    dy = r_sh[1] - l_sh[1] + r_hip[1] - l_hip[1]
    angle = np.arctan2(dy, dx) * 180 / np.pi
    # Much more permissive: accept nearly any prone angle
    return (abs(angle) < 45 or abs(angle) > 135)

def low_to_ground(kpts, frame_h):
    hips = [kpts[11], kpts[12]]
    ankles = [kpts[15], kpts[16]]
    avg_y = np.mean([p[1] for p in hips+ankles if p[2] > 0.4])
    return avg_y > frame_h * 0.5  # only require below mid-frame

def avg_confidence(kpts):
    return np.mean([pt[2] for pt in kpts])

def keypoints_bbox(kpts):
    xs = [pt[0] for pt in kpts if pt[2] > 0.2]
    ys = [pt[1] for pt in kpts if pt[2] > 0.2]
    if not xs or not ys:
        return None
    return [min(xs), min(ys), max(xs), max(ys)]

def bbox_center(bbox):
    x1, y1, x2, y2 = bbox
    return ((x1 + x2)/2, (y1 + y2)/2)

def bbox_area(bbox):
    x1, y1, x2, y2 = bbox
    return max(1, (x2-x1)*(y2-y1))

def bbox_dist(b1, b2):
    c1 = bbox_center(b1)
    c2 = bbox_center(b2)
    return np.linalg.norm(np.array(c1) - np.array(c2))

def keypoints_velocity(kpts_prev, kpts_next):
    # Returns mean movement for common keypoints (confidence > 0.4 in both frames)
    dists = []
    for (p0, p1) in zip(kpts_prev, kpts_next):
        if p0[2]>0.4 and p1[2]>0.4:
            d = np.linalg.norm(np.array(p1[:2])-np.array(p0[:2]))
            dists.append(d)
    if dists:
        return np.mean(dists)
    return 0

def id_bboxes_kpts(trackers, bboxes, kpts_list):
    # ID assignment naive (by nearest center)
    assigned = {}
    used = set()
    for tid, prev_bbox in trackers.items():
        min_dist, min_idx = 1e9, -1
        for idx, bbox in enumerate(bboxes):
            if idx in used:
                continue
            d = bbox_dist(prev_bbox, bbox)
            if d < min_dist:
                min_dist, min_idx = d, idx
        if min_idx >= 0 and min_dist < 100:
            assigned[tid] = min_idx
            used.add(min_idx)
    return assigned

def is_bbox_lie(bbox):
    x1, y1, x2, y2 = bbox
    w = x2 - x1
    h = y2 - y1
    if h < 10: return False # avoid zero-height bugs
    aspect = w / max(1, h)
    return aspect > 1.7

# --- Main detection and alert ---
def main():
    parser = argparse.ArgumentParser(description="Person incident (fall/fight/emergency) detection using YOLOv8-pose")
    parser.add_argument('--video', type=str, help="Path to video file")
    parser.add_argument('--camera', type=str, help="Camera source: 0 for webcam, or IP webcam URL")
    parser.add_argument('--visualize', action='store_true', help="Show detections visually")
    args = parser.parse_args()

    model = YOLO('yolov8n-pose.pt')

    if args.camera:
        source = int(args.camera) if args.camera.isdigit() else args.camera
        cap = cv2.VideoCapture(source)
    elif args.video:
        cap = cv2.VideoCapture(args.video)
    else:
        print("Error: Please specify --video or --camera.")
        return
    if not cap.isOpened():
        print("Could not open video.")
        return
    fps = cap.get(cv2.CAP_PROP_FPS) or FPS_ESTIMATE
    wait = int(1000 / fps)
    frame_w, frame_h = None, None

    fall_counters = defaultdict(int)      # bbox center tuple -> consecutive fall frames
    last_kpts_dict = {}                   # bbox center tuple -> previous kpts for velocity
    fight_counters = defaultdict(int)     # (idx_i, idx_j) -> consecutive fighting frames
    incident_cooldown = 0
    last_alert_time = 0
    last_aspect_ratios = {}  # person_id(center) -> prev aspect ratio

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        if frame_w is None:
            frame_h, frame_w = frame.shape[0], frame.shape[1]
        results = model(frame)
        kpts_per_person, bboxes, confs = [], [], []
        if hasattr(results[0], 'keypoints') and results[0].keypoints is not None:
            xy_attr = getattr(results[0].keypoints, 'xy', None)
            conf_attr = getattr(results[0].keypoints, 'conf', None)
            xy = xy_attr.cpu().numpy() if xy_attr is not None else None
            conf = conf_attr.cpu().numpy() if conf_attr is not None else None
            if xy is not None and conf is not None:
                for i in range(xy.shape[0]):
                    kpts = [(float(x), float(y), float(c)) for (x, y), c in zip(xy[i], conf[i])]
                    # --- Basic filtering ---
                    if avg_confidence(kpts) < 0.35:
                        continue
                    bbox = keypoints_bbox(kpts)
                    if bbox and bbox_area(bbox) > (frame_h*frame_w*0.01):  # Ignore tiny/false
                        kpts_per_person.append(kpts)
                        bboxes.append(bbox)
                        confs.append(avg_confidence(kpts))
        else:
            # No people in this frame
            if args.visualize:
                cv2.imshow('Person Event Detection', frame)
                if cv2.waitKey(wait) & 0xFF == 27: break
            continue

        # --- Track per-person falls ---
        falls = []
        new_last_kpts_dict = {}
        new_aspect_ratios = {}
        for idx, kpts in enumerate(kpts_per_person):
            bbox = bboxes[idx]
            c = bbox_center(bbox)
            was_fall = False
            # Robust: Mark as fall if horizontal+low, or lying aspect
            horizontal_and_low = is_horizontal_pose(kpts) and low_to_ground(kpts, frame_h)
            lying_aspect = is_bbox_lie(bbox)
            fall_flag = horizontal_and_low or lying_aspect
            if fall_flag:
                fall_counters[c] += 1
                was_fall = True
                if fall_counters[c] >= FALL_FRAMES_PERSIST:
                    falls.append(bbox)
            else:
                # Transition detector: standing-to-lying
                prev = last_aspect_ratios.get(c, 0)
                curr = (bbox[2]-bbox[0]) / max(1, (bbox[3]-bbox[1]))
                if prev < 1.2 and curr > 1.7:
                    falls.append(bbox)  # immediate fire on posture switch
                fall_counters[c] = 0
            new_last_kpts_dict[c] = kpts
            new_aspect_ratios[c] = (bbox[2]-bbox[0]) / max(1, (bbox[3]-bbox[1]))
        last_kpts_dict = new_last_kpts_dict
        last_aspect_ratios = new_aspect_ratios

        # --- Track per-pair "fight" events ---
        fights = []
        for i in range(len(bboxes)):
            for j in range(i+1, len(bboxes)):
                dist = bbox_dist(bboxes[i], bboxes[j])
                # Track motion for both people (must be high for both)
                vel_i = vel_j = 0
                c_i, c_j = bbox_center(bboxes[i]), bbox_center(bboxes[j])
                if c_i in last_kpts_dict:
                    vel_i = keypoints_velocity(last_kpts_dict[c_i], kpts_per_person[i])
                if c_j in last_kpts_dict:
                    vel_j = keypoints_velocity(last_kpts_dict[c_j], kpts_per_person[j])
                pair = tuple(sorted([i,j]))
                if (dist < FIGHT_DIST_THRESH and
                    vel_i > FIGHT_MOVEMENT_THRESH and vel_j > FIGHT_MOVEMENT_THRESH):
                    fight_counters[pair] += 1
                    if fight_counters[pair] >= FIGHT_PERSIST:
                        fights.append((bboxes[i], bboxes[j]))
                else:
                    fight_counters[pair] = 0

        # --- Emergency detection extension: Can be extended similarly ---
        alert = False
        alert_type = None
        reason = None
        if len(falls) > 0:
            alert = True
            alert_type = "FALL"
            reason = "Fall or collapse detected"
        elif len(fights) > 0:
            alert = True
            alert_type = "FIGHT"
            reason = "Fight or violent interaction detected"
        # --- Cooldown logic to prevent spamming alerts ---
        now = time.time()
        if alert and (now - last_alert_time > 10):
            imgpath = f"person_alert_{int(now)}.jpg"
            cv2.imwrite(imgpath, frame)
            message = f"{alert_type} detected at {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n" + reason
            send_alert_email(imgpath, message, alert_type)
            firebase_sender.send_alert_to_firebase(
                alert_type=alert_type,
                video_path=imgpath,
                timestamp=now,
                video_source=args.video if args.video else (args.camera or "camera"),
                message=message,
                lat=None, lng=None, location_name=None
            )
            last_alert_time = now
        # --- Visualization ---
        if args.visualize:
            vis = frame.copy()
            for bbox in bboxes:
                x1, y1, x2, y2 = map(int, bbox)
                cv2.rectangle(vis, (x1,y1), (x2,y2), (0,255,0), 2)
            for bbox in falls:
                x1, y1, x2, y2 = map(int, bbox)
                cv2.rectangle(vis, (x1,y1), (x2,y2), (0,0,255), 3)
                cv2.putText(vis, "FALL", (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 3)
            for (b1, b2) in fights:
                x1, y1, x2, y2 = map(int, b1)
                x3, y3, x4, y4 = map(int, b2)
                cv2.rectangle(vis, (x1,y1), (x2,y2), (0,165,255), 3)
                cv2.rectangle(vis, (x3,y3), (x4,y4), (0,165,255), 3)
                xc, yc = int((x2+x3)/2), int((y2+y3)/2)
                cv2.putText(vis, "FIGHT", (xc, yc), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,165,255), 3)
            cv2.imshow('Person Event Detection', vis)
            if cv2.waitKey(wait) & 0xFF == 27: break
    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
