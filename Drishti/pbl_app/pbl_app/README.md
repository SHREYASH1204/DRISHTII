# 📱 DRISHTI Mobile App

This Flutter application is a core component of the **DRISHTI** Intelligent Crowd Monitoring System. It serves as an on-field alerting and monitoring tool for security personnel and field officers.

## 🌟 Key Features
- **Real-time Push Notifications**: Instant alerts when crowd density reaches risky levels.
- **Offline Mode**: Synchronizes alerts with a local SQLite database, allowing field officers to view alert history even without internet connectivity.
- **Video Playback**: Stream or download video snapshots associated with specific alerts.
- **Incident History**: Interactive log of past crowd density anomalies and missing person alerts.
- **Direct Backend Integration**: Connects to the DRISHTI Python REST API for local data fetching.

## 🛠️ Tech Stack
- **Framework**: Flutter (Dart)
- **Local Database**: SQLite (`sqflite`)
- **Cloud Notification**: Firebase Cloud Messaging (FCM)
- **Networking**: `dio` / `http` for REST API communication.

## 🚀 Getting Started

### 1. Configure the API Base URL
The app needs to know the IP address of your DRISHTI Backend Server (running `start_server.py`). 
Update the `baseUrl` in your configuration (usually in `lib/constants/api_constants.dart` or similar) to:
`http://Your_PC_IP:5000/api`

### 2. Run the App
```bash
flutter pub get
flutter run
```

---
*Part of the DRISHTI Intelligent Crowd Monitoring Ecosystem.*
