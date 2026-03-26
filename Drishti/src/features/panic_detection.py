import cv2
import numpy as np
import argparse
from collections import deque
import os
import smtplib
from email.message import EmailMessage
from firebase_alert_sender import firebase_sender
import datetime

# Panic detection parameters
FLOW_WINDOW = 15  # Frames to analyze for panic patterns
ENTROPY_THRESH = 3.0  # Less sensitive to entropy/noise
VELOCITY_VAR_THRESH = 1.2  # Less sensitive to random speed variance
ACCELERATION_THRESH = 0.5  # Less sensitive to acceleration noise
PANIC_FRAMES = 10  # Consecutive frames to confirm panic
ALERT_EMAIL_SECONDS = 3  # Email after panic persists

# Email settings (same as before)
SENDER = 'shreyashgupta781@gmail.com'
PASSWORD = 'mhde bcky tqqm spig'
RECIPIENT = 'shreyashgupta401@gmail.com'

MIN_FLOW_VECTOR_COUNT = 20        # Ignore sparse/empty frames
MIN_AVG_FLOW_MAG = 1.5            # Ignore very weak movement (likely non-crowd)

from collections import deque
ROLL_MEAN_WINDOW = 20    # Frames for rolling baseline

entropy_hist = deque(maxlen=ROLL_MEAN_WINDOW)
vel_var_hist = deque(maxlen=ROLL_MEAN_WINDOW)

def sudden_spike(curr, hist, thresh=1.5):
    if len(hist) < hist.maxlen:
        return False
    mu, sigma = np.mean(hist), np.std(hist)
    return curr > (mu + thresh * sigma)

def send_alert_email(img_path, message_text):
    msg = EmailMessage()
    msg['Subject'] = 'URGENT: Panic Pattern Detected!'
    msg['From'] = SENDER
    msg['To'] = RECIPIENT
    msg.set_content(message_text)
    with open(img_path, 'rb') as f:
        img_data = f.read()
    msg.add_attachment(img_data, maintype='image', subtype='png', filename=os.path.basename(img_path))
    with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
        smtp.login(SENDER, PASSWORD)
        smtp.send_message(msg)
    print(f"[EMAIL] PANIC ALERT: {img_path} to {RECIPIENT}")

def calculate_movement_entropy(flow_vectors):
    """Calculate entropy of movement directions - high entropy = chaotic movement"""
    if len(flow_vectors) == 0:
        return 0
    
    # Get movement directions
    angles = np.arctan2(flow_vectors[:, 1], flow_vectors[:, 0])
    
    # Create histogram of directions (8 bins)
    hist, _ = np.histogram(angles, bins=8, range=(-np.pi, np.pi))
    hist = hist / np.sum(hist)  # Normalize
    
    # Calculate entropy
    entropy = -np.sum(hist * np.log2(hist + 1e-10))
    return entropy

def detect_panic_patterns(flow_vectors, prev_flow_vectors):
    """Detect panic patterns in movement"""
    if len(flow_vectors) == 0 or len(prev_flow_vectors) == 0:
        return False, 0, 0, 0
    
    # 1. Movement entropy (chaotic vs organized movement)
    entropy = calculate_movement_entropy(flow_vectors)
    
    # 2. Velocity variance (people moving at very different speeds)
    velocities = np.linalg.norm(flow_vectors, axis=1)
    velocity_variance = np.var(velocities) if len(velocities) > 1 else 0
    
    # 3. Acceleration (rapid changes in movement)
    if len(flow_vectors) == len(prev_flow_vectors):
        acceleration = np.mean(np.linalg.norm(flow_vectors - prev_flow_vectors, axis=1))
    else:
        acceleration = 0
    
    # Panic detection logic
    panic_detected = (
        entropy > ENTROPY_THRESH or  # Chaotic movement
        velocity_variance > VELOCITY_VAR_THRESH or  # Very different speeds
        acceleration > ACCELERATION_THRESH  # Rapid acceleration
    )
    
    return panic_detected, entropy, velocity_variance, acceleration

def parse_roi(roi_str, frame_shape):
    if roi_str:
        x, y, w, h = map(int, roi_str.split(','))
        return (x, y, w, h)
    else:
        return (0, 0, frame_shape[1], frame_shape[0])

def main():
    parser = argparse.ArgumentParser(description="Real-time panic pattern detection from camera or video")
    parser.add_argument('--video', type=str, help="Path to video file")
    parser.add_argument('--camera', type=str, help="Camera source: 0 for webcam, or IP webcam URL")
    parser.add_argument('--roi', type=str, default=None, help="ROI as x,y,w,h (default is full frame)")
    parser.add_argument('--visualize', action='store_true', help="Show video with panic detection overlay")
    args = parser.parse_args()

    # Determine input source
    if args.camera:
        if args.camera.isdigit():
            cap = cv2.VideoCapture(int(args.camera))
        else:
            cap = cv2.VideoCapture(args.camera)
        print(f"Using live camera: {args.camera}")
    elif args.video:
        cap = cv2.VideoCapture(args.video)
        print(f"Using video file: {args.video}")
    else:
        print("Error: Please specify either --video or --camera")
        return

    if not cap.isOpened():
        print("Could not open video source.")
        return

    ret, frame = cap.read()
    if not ret:
        print("Failed to read from source.")
        return

    roi = parse_roi(args.roi, frame.shape)
    x, y, w, h = roi
    
    # Initialize optical flow
    prev_gray = None
    flow_vectors_history = deque(maxlen=FLOW_WINDOW)
    panic_counter = 0
    alert_active = False
    alert_start_time = None
    email_sent = False
    frame_count = 0
    
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        fps = 30

    print("Starting panic pattern detection...")
    print("Press 'Esc' to exit, 'Space' to pause")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_count += 1
        timestamp_sec = frame_count / fps
        
        # Extract ROI
        roi_frame = frame[y:y+h, x:x+w]
        gray = cv2.cvtColor(roi_frame, cv2.COLOR_BGR2GRAY)
        
        if prev_gray is not None:
            # Calculate optical flow
            flow = cv2.calcOpticalFlowPyrLK(
                prev_gray, gray, 
                np.array([[w//2, h//2]], dtype=np.float32).reshape(-1, 1, 2),
                None,
                winSize=(15, 15),
                maxLevel=2,
                criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 10, 0.03)
            )[0]
            
            # Alternative: Dense optical flow for better crowd analysis
            dense_flow = cv2.calcOpticalFlowFarneback(
                prev_gray, gray, None, 0.5, 3, 15, 3, 5, 1.2, 0
            )
            
            # Sample flow vectors from dense flow
            step = 10
            flow_vectors = []
            for i in range(0, h, step):
                for j in range(0, w, step):
                    if i < dense_flow.shape[0] and j < dense_flow.shape[1]:
                        fx, fy = dense_flow[i, j]
                        if abs(fx) > 0.5 or abs(fy) > 0.5:  # Filter out small movements
                            flow_vectors.append([fx, fy])
            
            if len(flow_vectors) > 0:
                flow_vectors = np.array(flow_vectors)
                flow_vectors_history.append(flow_vectors)
                # Detect panic patterns
                if len(flow_vectors_history) >= 2:
                    # Calculate metrics for this step
                    # 1. Movement entropy
                    entropy = calculate_movement_entropy(flow_vectors)
                    # 2. Velocity variance
                    velocities = np.linalg.norm(flow_vectors, axis=1)
                    vel_var = np.var(velocities) if len(velocities) > 1 else 0
                    # 3. Acceleration
                    prev_flow_vectors = flow_vectors_history[-2]
                    if len(flow_vectors) == len(prev_flow_vectors):
                        acceleration = np.mean(np.linalg.norm(flow_vectors - prev_flow_vectors, axis=1))
                    else:
                        acceleration = 0
                    # Rolling window/spike logic (trend-aware)
                    entropy_hist.append(entropy)
                    vel_var_hist.append(vel_var)
                    entropy_spike = sudden_spike(entropy, entropy_hist)
                    vel_var_spike = sudden_spike(vel_var, vel_var_hist)
                    # Only fire panic alert if at least two of:
                    panic_metric_votes = sum([entropy_spike, vel_var_spike, acceleration > ACCELERATION_THRESH])
                    panic_detected = panic_metric_votes >= 2
                    if panic_detected:
                        panic_counter += 1
                        if panic_counter >= PANIC_FRAMES:
                            if not alert_active:
                                alert_active = True
                                alert_start_time = timestamp_sec
                                email_sent = False
                                print(f"\nPANIC DETECTED at {timestamp_sec:.1f}s! [Trend/Spike] Entropy: {entropy:.2f} (spike={entropy_spike}), Vel Var: {vel_var:.2f} (spike={vel_var_spike}), Accel: {acceleration:.2f}")
                    else:
                        panic_counter = 0
                        alert_active = False
                        alert_start_time = None
                        email_sent = False
                    # Email and Firebase alert if panic persists
                    if alert_active and not email_sent and alert_start_time and (timestamp_sec - alert_start_time) >= ALERT_EMAIL_SECONDS:
                        imgpath = f"panic_alert_{frame_count}.png"
                        cv2.imwrite(imgpath, roi_frame)
                        send_alert_email(imgpath, f"Panic pattern detected at {timestamp_sec:.2f}s - (entropy/vel-var/accel spike)\nEntropy: {entropy:.2f}, Vel Var: {vel_var:.2f}, Acceleration: {acceleration:.2f}")
                        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        video_source = os.path.basename(args.video) if args.video else 'live_camera'
                        firebase_sender.send_alert_to_firebase(
                            alert_type="PANIC",
                            video_path=imgpath,
                            timestamp=timestamp_sec,
                            video_source=video_source,
                            message=f"Panic pattern detected - Chaotic crowd movement at {now}.",
                            lat=None, lng=None, location_name=None
                        )
                        email_sent = True

            flow_magnitudes = np.linalg.norm(flow_vectors, axis=1) if len(flow_vectors) > 0 else []
            if len(flow_vectors) < MIN_FLOW_VECTOR_COUNT or np.mean(flow_magnitudes) < MIN_AVG_FLOW_MAG:
                # Too little actual crowd (likely noise or empty frame), skip alert logic for this frame
                alert_active = False
                panic_counter = 0
                prev_gray = gray.copy()
                continue  # Skip to next frame

        prev_gray = gray.copy()

        # Visualization
        if args.visualize:
            vis_frame = roi_frame.copy()
            
            # Draw flow vectors
            if len(flow_vectors_history) > 0:
                current_flow = flow_vectors_history[-1]
                for i, (fx, fy) in enumerate(current_flow[:50]):  # Show max 50 vectors
                    if i % 5 == 0:  # Show every 5th vector
                        start_x, start_y = (i // (w//step)) * step, (i % (w//step)) * step
                        end_x = int(start_x + fx * 5)
                        end_y = int(start_y + fy * 5)
                        color = (0, 255, 0) if not alert_active else (0, 0, 255)
                        cv2.arrowedLine(vis_frame, (start_x, start_y), (end_x, end_y), color, 1)
            
            # Status text
            status = "NORMAL"
            color = (0, 255, 0)
            if panic_counter > 0:
                status = f"PANIC DETECTED ({panic_counter}/{PANIC_FRAMES})"
                color = (0, 0, 255)
            if alert_active:
                status = "🚨 PANIC ALERT! 🚨"
                color = (0, 0, 255)
            
            cv2.putText(vis_frame, status, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
            
            if len(flow_vectors_history) > 0:
                current_flow = flow_vectors_history[-1]
                if len(current_flow) > 0:
                    entropy = calculate_movement_entropy(current_flow)
                    velocities = np.linalg.norm(current_flow, axis=1)
                    vel_var = np.var(velocities) if len(velocities) > 1 else 0
                    cv2.putText(vis_frame, f"Entropy: {entropy:.2f}", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                    cv2.putText(vis_frame, f"Vel Var: {vel_var:.2f}", (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            cv2.imshow('Panic Detection', vis_frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == 27:  # Esc
                break
            elif key == ord(' '):  # Space to pause
                cv2.waitKey(0)

    cap.release()
    if args.visualize:
        cv2.destroyAllWindows()
    
    print("Panic detection stopped.")

if __name__ == "__main__":
    main()
