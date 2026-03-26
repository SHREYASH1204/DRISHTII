# 🔌 True Offline Crowd Detection Mode

This guide explains how the crowd detection system works completely offline without any internet connectivity.

## 🚀 Key Features

### ✅ **No Internet Required**
- All processing happens locally on your machine
- No external API calls or cloud services
- Works in completely isolated environments

### 🔊 **Local Alert Mechanisms**
- **Sound Alerts**: Windows system beeps for immediate attention
- **System Notifications**: Windows toast notifications
- **File Logging**: All alerts saved to `offline_alerts.json`
- **Video Evidence**: Emergency videos saved locally

### 📱 **Mobile Camera Support**
- Works with IP webcams from mobile devices
- Immediate alerts for mobile monitoring
- Cooldown system to prevent spam

## 🛠️ How It Works

### 1. **Crowd Detection**
- Uses OpenCV's background subtraction (MOG2)
- Analyzes frame-by-frame density changes
- Detects spikes, sustained congestion, and acceleration patterns

### 2. **Alert Types**
- **RED ALERT**: Critical crowd density detected
- **YELLOW ALERT**: Early warning - density accelerating

### 3. **Local Notifications**
- **Sound**: Different beep patterns for different alert levels
- **Visual**: Windows toast notifications with alert details
- **Logging**: JSON file with timestamp, type, and video evidence

## 📋 Usage

### Video File Analysis
```bash
python src/features/detect_density_alert.py --video "your_video.mp4" --visualize
```

### Live Camera Monitoring
```bash
python src/features/detect_density_alert.py --camera 0 --visualize
```

### Mobile IP Camera
```bash
python src/features/detect_density_alert.py --camera "http://192.168.1.100:8080/video" --visualize
```

### Test Offline Mode
```bash
python test_offline_mode.py
```

## ⚙️ Configuration

### Alert Settings
```python
# Alert timing (seconds)
ALERT_NOTIFICATION_SECONDS = 2      # Red alert delay
YELLOW_ALERT_NOTIFICATION_SECONDS = 3  # Yellow alert delay

# Detection sensitivity
Z_THRESH = 3.5                      # Spike detection threshold
PERSISTENT_THRESH = 0.18            # Sustained density threshold
ACCEL_THRESH = 0.001                # Acceleration threshold

# Alert mechanisms
ENABLE_SOUND_ALERTS = True          # Windows beep sounds
ENABLE_SYSTEM_NOTIFICATIONS = True  # Windows toast notifications
ENABLE_FILE_LOGGING = True          # JSON log file
```

### Location Configuration
The system automatically creates `location_config.json` for offline location tracking:
```json
{
  "default_location": {
    "name": "Camera Location",
    "lat": null,
    "lng": null,
    "description": "Offline mode - location not available"
  }
}
```

## 📁 Generated Files

### Alert Videos
- `red_alert_YYYYMMDD_HHMMSS.mp4` - Critical alerts
- `yellow_alert_YYYYMMDD_HHMMSS.mp4` - Early warnings

### Log Files
- `offline_alerts.json` - Complete alert history
- `location_config.json` - Camera location settings

## 🔧 Troubleshooting

### No Sound Alerts
- Check Windows audio settings
- Ensure `ENABLE_SOUND_ALERTS = True`
- Test with: `winsound.Beep(1000, 500)`

### No System Notifications
- Check Windows notification settings
- Ensure `ENABLE_SYSTEM_NOTIFICATIONS = True`
- Run as administrator if needed

### Camera Not Working
- Check camera permissions
- Try different camera indices (0, 1, 2...)
- For IP cameras, verify URL format

## 🎯 Use Cases

### 1. **Emergency Situations**
- Stadiums, concerts, festivals
- Shopping malls, train stations
- Any crowded venue without reliable internet

### 2. **Remote Monitoring**
- Construction sites
- Remote facilities
- Areas with poor connectivity

### 3. **Privacy-Sensitive Locations**
- No data sent to external servers
- Complete local processing
- Full control over data

## 📊 Alert Log Format

```json
[
  {
    "timestamp": "2024-01-15T14:30:25.123456",
    "alert_type": "RED",
    "video_file": "red_alert_20240115_143025.mp4",
    "video_timestamp": 45.2,
    "source": "crowded_video.mp4",
    "email_sent": true,
    "offline_mode": true
  }
]
```

## 🚨 Emergency Response

When alerts are triggered:

1. **Immediate**: Sound beeps and visual notifications
2. **Evidence**: Video recording of the incident
3. **Logging**: Timestamp and details saved
4. **Action**: Manual intervention required

## 🔒 Security & Privacy

- **No Data Transmission**: Everything stays local
- **No Cloud Dependencies**: No external services
- **Full Control**: You own all data and processing
- **Offline First**: Designed for isolated environments

## 📞 Support

For issues with offline mode:
1. Check generated log files
2. Verify Windows permissions
3. Test with `test_offline_mode.py`
4. Review configuration settings

---

**🎉 The system is now fully offline-capable and will work without any internet connection!**




