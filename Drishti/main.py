import argparse
import os
import sys
import pandas as pd
import random
from datetime import datetime, timedelta

try:
    from ultralytics import YOLO
    import cv2
except ImportError:
    YOLO = None
    cv2 = None


def detect_people_in_frames(input_folder, output_csv, model_weights="yolov8n.pt"):
    if not os.path.isdir(input_folder):
        print(f"[ERROR] Input folder does not exist: {input_folder}\nPlease create the folder and add images before running detection.")
        sys.exit(1)
    image_files = [f for f in sorted(os.listdir(input_folder)) if f.lower().endswith((".jpg", ".png", ".jpeg"))]
    if not image_files:
        print(f"[ERROR] No image files (.jpg, .png, .jpeg) found in: {input_folder}\nPlease add frames to process.")
        sys.exit(1)
    if YOLO is None or cv2 is None:
        print("[ERROR] Ultralytics YOLO or OpenCV not installed. Cannot run real detection. Use --simulate for test data.")
        sys.exit(1)
    model = YOLO(model_weights)
    results = []
    for frame in image_files:
        img_path = os.path.join(input_folder, frame)
        img = cv2.imread(img_path)
        yolo_result = model(img)[0]
        person_count = (yolo_result.boxes.cls.cpu().numpy() == 0).sum()
        # For real data, density or avg_speed would be calculated via more advanced methods
        results.append({
            'frame_id': frame,
            'person_count': int(person_count)
        })
    pd.DataFrame(results).to_csv(output_csv, index=False)
    print(f"Detection complete. Results saved: {output_csv}")


def simulate_detection(output_csv, num_frames, min_count, max_count):
    print(f"Generating {num_frames} synthetic frames with dynamic features...")
    now = datetime.now()
    results = []
    area = 100   # Simulate fixed area (sq meters)
    speed = 1.5  # Start avg_speed (arbitrary units)
    for i in range(num_frames):
        frame_id = f"frame_{i+1:04d}.jpg"
        timestamp = (now + timedelta(seconds=i*2)).isoformat()
        # Simulate crowd patterns
        person_count = random.randint(min_count, max_count)
        # Simulate density (people per sq meter)
        density = person_count / area
        # Simulate speed: random walk + occasional dips/spikes
        if random.random() < 0.1:
            speed += random.uniform(-0.8,0.5) # Sudden slowdown/spike
        else:
            speed += random.uniform(-0.2,0.2)
        speed = max(0.1, min(speed, 3.0))  # Clamp speed
        results.append({
            'frame_id': frame_id,
            'timestamp': timestamp,
            'person_count': person_count,
            'density': density,
            'avg_speed': speed
        })
    df = pd.DataFrame(results)
    # Compute dynamic features
    df['delta_density'] = df['density'].diff().fillna(0)
    df['acceleration'] = df['avg_speed'].diff().fillna(0)
    df['congestion_index'] = df['density'] * (1.5 - df['avg_speed'])  # High when density up, speed drops
    # Risk: rapid density increase or slow speed and high congestion
    risk1 = abs(df['delta_density']) > 0.07
    risk2 = df['congestion_index'].rolling(4).max() > 0.45
    risk3 = df['acceleration'].rolling(3).sum() < -0.9  # Sudden speed drops
    df['risk_label'] = ((risk1 & risk2) | risk3).astype(int)
    df.to_csv(output_csv, index=False)
    print(f"Synthetic data complete. Results saved: {output_csv}")


def main():
    parser = argparse.ArgumentParser(description="Crowd Detection CLI")
    parser.add_argument('detect', nargs='?', help="Run person detection OR synthetic frame simulation")
    parser.add_argument('--input', type=str, help="Input folder with frames/images")
    parser.add_argument('--output', type=str, default='data/detections.csv', help="Output CSV path")
    parser.add_argument('--simulate', action='store_true', help="Simulate detection instead of running a model")
    parser.add_argument('--frames', type=int, default=100, help="Number of frames to simulate")
    parser.add_argument('--min', type=int, default=5, help="Minimum people per frame (synthetic)")
    parser.add_argument('--max', type=int, default=20, help="Maximum people per frame (synthetic)")
    args = parser.parse_args()

    if args.simulate:
        simulate_detection(args.output, args.frames, args.min, args.max)
    elif args.detect and args.input:
        detect_people_in_frames(args.input, args.output)
    else:
        print("[Usage] python main.py detect --input data/frames_folder --output data/detections.csv\n       python main.py detect --simulate --frames 100 --min 5 --max 20 --output data/detections.csv")

if __name__ == "__main__":
    main()
