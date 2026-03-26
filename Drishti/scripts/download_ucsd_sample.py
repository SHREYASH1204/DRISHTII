import os
import requests
import zipfile
import shutil

PETS_URL = "https://www.cvg.reading.ac.uk/PETS2009/Official_S2_L1_videos.2.zip"
ZIP_LOCAL = "data/PETS2009.zip"
DATA_EXTRACT = "data/PETS2009"
FRAME_SAMPLE_FOLDER = "data/sample_frames"

# Download and extract PETS2009 dataset
# Uses S2_L1 (multiple camera view) as sample

def download_pets2009_and_sample_frames():
    os.makedirs("data", exist_ok=True)
    if not os.path.exists(ZIP_LOCAL):
        print(f"Downloading PETS2009 dataset (~290MB, please wait)...")
        with requests.get(PETS_URL, stream=True) as r:
            r.raise_for_status()
            with open(ZIP_LOCAL, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        print("Download complete.")
    else:
        print("ZIP file already exists, skipping download.")

    if not os.path.exists(DATA_EXTRACT):
        print("Extracting ZIP...")
        with zipfile.ZipFile(ZIP_LOCAL, 'r') as zip_ref:
            zip_ref.extractall(DATA_EXTRACT)
    else:
        print("Dataset already extracted.")
    # Find a folder with .jpg or .jpeg frames
    # We'll use 'data/PETS2009/Official_S2_L1_videos/S2_L1/Time_12-34/View_001' as an example.
    img_folder = os.path.join(DATA_EXTRACT, 'Official_S2_L1_videos', 'S2_L1', 'Time_12-34', 'View_001')
    if os.path.exists(img_folder):
        frames = [f for f in os.listdir(img_folder) if f.lower().endswith(('.jpg', '.jpeg'))][:10]
        os.makedirs(FRAME_SAMPLE_FOLDER, exist_ok=True)
        for fname in frames:
            shutil.copy(os.path.join(img_folder, fname), os.path.join(FRAME_SAMPLE_FOLDER, fname))
        print(f"Copied {len(frames)} frames to {FRAME_SAMPLE_FOLDER}.")
        print("Now run: python main.py detect --input data/sample_frames")
    else:
        print("[ERROR] Could not find PETS2009 frame directory. Please check extraction.")

if __name__ == "__main__":
    download_pets2009_and_sample_frames()
