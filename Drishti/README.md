# 👁️ DRISHTI: Intelligent Crowd Monitoring & Stampede Prediction System

**DRISHTI** (Divine Vision) is a comprehensive, AI-powered ecosystem designed for real-time crowd density monitoring, anomaly detection, and stampede risk prediction. By leveraging state-of-the-art Computer Vision (YOLOv8), predictive modeling, and a synchronized multi-platform architecture (Web + Mobile + Cloud), DRISHTI provides early warning signals to help prevent crowd-related disasters in high-traffic venues.

---

## 🌟 Key Features

### 🧠 Core Intelligence & AI
- **Real-time Density Detection**: High-accuracy people counting using **MOG2 Background Subtraction** optimized for dense crowds and real-time computation.
- **Motion & Flow Analysis**: Tracking crowd velocity, acceleration, and spatial distribution using rolling density buffers.
- **Predictive Risk Assessment**: Forecasting risks using **Z-Score analysis** (sudden spikes) and **Persistence thresholds** (sustained congestion).
- **Missing Person Identification**: Integrated face matching using **HOG-based Face Recognition** compared against Cloud-synced reference profiles.

### 💻 Unified Monitoring Dashboard
- **Live Multi-Camera Feeds**: Monitor multiple surveillance nodes from a single interface.
- **Interactive Heatmaps**: Visual representation of crowd intensity across monitored areas.
- **Missing Persons Finder**: Integrated face/person matching module to assist in locating lost individuals.
- **Lost & Found Management**: Centralized registry for reporting and recovering items.

### 📱 Field Connectivity (Mobile App)
- **Real-time Push Alerts**: Instant notifications for field officers when risk thresholds are exceeded.
- **Offline Data Sync**: Local SQLite storage ensures monitoring continues even during network patches.
- **Alert History & Analytics**: Access detailed logs of past incidents with video snapshots.

### ☁️ Cloud & Infrastructure
- **Firebase Synchronization**: Real-time cloud sync for seamless data flow between the backend, web, and mobile app.
- **Scalable Backend**: Multi-threaded Python server handles heavy CV processing while serving REST APIs.

---

## 🛠️ Technological Stack

| Component | technologies |
| :--- | :--- |
| **Backend** | Python 3.10+, FastAPI, Flask, OpenCV |
| **Mobile App** | Flutter 3.x, Dart, Firebase Messaging |
| **Web Dashboard** | HTML5, CSS3 (Glassmorphism), Vanilla JavaScript, Firebase JS SDK |
| **Database/Cloud** | Firebase Firestore, Firebase Storage, SQLite (Offline Cache) |

---

## 📂 Project Structure

```text
DRISHTI/
├── dashboard/               # Web Application (Frontend)
│   ├── css/                 # Premium UI Styles
│   ├── js/                  # Core Frontend Logic (Alerts, Firebase, etc.)
│   └── index.html           # Main Entry Point
├── pbl_app/                 # Mobile Application (Flutter)
│   └── pbl_app/             # Flutter Source Code
├── src/                     # Core Backend Assets
│   └── features/            # ML Modules (Density detection, Missing persons)
├── data/                    # Local Datasets & Detection Logs
├── scripts/                 # Utility Scripts
├── main.py                  # Main CLI for Detection & Simulation
├── start_server.py          # Unified Server Launcher
├── mobile_api_server.py      # Flask REST API for Mobile Connectivity
├── firebase_sync_utility.py  # Cloud Data Sync Engine
└── requirements.txt         # Python Dependencies
```

---

## ⚙️ Installation & Setup

### 1. Prerequisites
- **Python 3.10** or higher.
- **Flutter SDK** (for mobile app development).
- **Firebase Project**: Create a project in the [Firebase Console](https://console.firebase.google.com/).
  - Enable **Firestore** and **Storage**.
  - Download the `service-account.json` and place it in the root directory.

### 2. Backend Initialization
```bash
# Clone the repository
git clone https://github.com/yourusername/DRISHTI.git
cd DRISHTI

# Install Python requirements
pip install -r requirements.txt
```

### 3. Firebase Configuration
- Place your `firebase-service-account.json` in the root folder.
- Update `dashboard/js/firebase-config.js` with your Web App configuration.

### 4. Setup Sample Media
Ensure `sample_videos/` contains the necessary MP4 files for simulation/testing.

---

## 🏃 Execution Guide

### 🚀 Step 1: Start the Backend Server
This launches the REST API (Port 5000) and enables mobile access.
```bash
python start_server.py
```
*(Alternatively, run `START_SERVER.bat` on Windows)*

### 🛰️ Step 2: Start Background Sync
Ensure alerts are pushed to the cloud in real-time:
```bash
python background_sync_service.py
```

### 📊 Step 3: Launch Web Dashboard
Open `dashboard/index.html` in your browser. (Ideally served via a local server like Live Server).

### 📱 Step 4: Run Mobile App
```bash
cd pbl_app/pbl_app
flutter run
```

## 📈 Technical Implementation Details

### Crowd Density (detect_density_alert.py)
- **Method**: CV2 MOG2 Background Subtraction + Foreground Pixel Ratio analysis.
- **Alert Tiers**:
  - **🟡 YELLOW**: Triggered by extreme **Density Acceleration** or center-zone surges.
  - **🔴 RED**: Triggered by **Z-Score Spikes** (relative to 60-frame mean) or **Persistent Density** (>18% for 45+ frames).
- **Proximity Dispatch**: Automatically notifies nearby mobile users via Firebase/SMS based on camera GPS coordinates.

### Missing Person (detect_missing_person.py)
- **Method**: dlib HOG-based encoding and face recognition (0.68 tolerance).
- **Synchronization**: Auto-polls Firebase every 60 seconds for new reports.
- **Verification**: Cross-references every 5th frame against Cloud-stored reference photos from Cloudinary.

---

## 🔧 Configuration
- **Location Config**: Edit `location_config.json` to define monitoring zones and GPS coordinates.
- **Risk Thresholds**: Adjust parameters in `src/features/detect_density_alert.py` for sensitivity tuning.

## 📚 Detailed Documentation

For deep-dives into specific system modules, refer to the guides in the `docs/` directory:
- [🚀 Accuracy Improvements](file:///c:/Users/shrey/Desktop/DRISHTI/Drishti/docs/ACCURACY_IMPROVEMENTS.md) 
- [⚠️ Alert System Explanation](file:///c:/Users/shrey/Desktop/DRISHTI/Drishti/docs/ALERT_SYSTEM_EXPLANATION.md) — Comprehensive logic breakdown of risk calculations.
- [🔥 Firebase Setup Guide](file:///c:/Users/shrey/Desktop/DRISHTI/Drishti/docs/FIREBASE_SETUP.md) — Step-by-step instructions for cloud connectivity.
- [📱 Mobile Monitoring Guide](file:///c:/Users/shrey/Desktop/DRISHTI/Drishti/docs/MOBILE_MONITORING_GUIDE.md) — Setting up the Flutter application.
- [📡 Offline Mode Guide](file:///c:/Users/shrey/Desktop/DRISHTI/Drishti/docs/OFFLINE_MODE_GUIDE.md) — Understanding the local SQLite synchronization mechanism.

---

## 🤝 Contribution
Contributions are welcome! Please ensure you follow the project's coding standards and submit a PR for any new features or bug fixes.

## 📜 License
This project is licensed under the MIT License - see the LICENSE file for details.

---
*Developed with ❤️ for Public Safety.*
