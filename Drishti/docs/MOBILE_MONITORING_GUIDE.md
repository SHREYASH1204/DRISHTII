# 📱 Mobile Monitoring Guide

## 🚀 **Immediate Alert System for Mobile IP Webcam**

### **How It Works:**
- **Mobile Detection:** Automatically detects when using IP webcam URL
- **Immediate Alerts:** Sends alerts instantly when threshold is exceeded
- **No Waiting:** No need to wait for sustained duration like video files
- **Cooldown Protection:** 30-second cooldown to prevent spam alerts

---

## 📋 **Usage:**

### **1. Start Mobile Monitoring:**
```bash
python src/features/detect_density_alert.py --camera http://192.168.1.100:8080/video --visualize
```

### **2. What Happens:**
- ✅ **Immediate Detection:** Alerts sent as soon as threshold exceeded
- ✅ **Email Alerts:** Sent instantly to your email
- ✅ **Firebase Alerts:** Sent to your Flutter app instantly
- ✅ **Location Tracking:** GPS coordinates from your phone
- ✅ **Video Recording:** Emergency videos saved locally

---

## ⚙️ **Alert Behavior:**

### **Video File Mode (Normal):**
- **RED ALERT:** Wait 3 seconds before sending email
- **YELLOW ALERT:** Wait 5 seconds before sending email

### **Mobile IP Webcam Mode (Immediate):**
- **RED ALERT:** Send email **instantly** when detected
- **YELLOW ALERT:** Send email **instantly** when detected
- **Cooldown:** 30 seconds between alerts to prevent spam

---

## 🔧 **Configuration:**

### **Alert Thresholds:**
```python
ALERT_EMAIL_SECONDS = 3          # For video files
YELLOW_ALERT_EMAIL_SECONDS = 5   # For video files
MOBILE_IMMEDIATE_ALERT = True    # For mobile monitoring
mobile_alert_cooldown = 30       # 30 seconds between mobile alerts
```

### **Location Setup:**
1. **Automatic:** Uses your phone's GPS coordinates
2. **Manual:** Edit `location_config.json` if needed

---

## 📱 **Mobile App Integration:**

### **Flutter App Alerts:**
- **Real-time:** Alerts appear instantly in your app
- **Location:** Shows GPS coordinates from your phone
- **Images:** Emergency frame images uploaded to Cloudinary
- **Video:** Emergency videos saved and linked

---

## 🎯 **Example Output:**

```
[MOBILE] Using mobile IP webcam: http://192.168.1.100:8080/video
[MOBILE] Immediate alert mode enabled - alerts will be sent instantly!

⚠️ YELLOW ALERT at frame 18 (t=0.8s): Crowd density accelerating rapidly
[MOBILE] YELLOW ALERT - Sending immediate alert (mobile mode)
📧 YELLOW ALERT EMAIL SENT: yellow_alert_20241210_143052.mp4
📱 Alert sent to Firebase: YELLOW alert at 0.8

🚨 RED ALERT - EMERGENCY RECORDING STARTED at 2.5s
[MOBILE] RED ALERT - Sending immediate alert (mobile mode)
📧 RED ALERT EMAIL SENT: red_alert_20241210_143055.mp4
📱 Alert sent to Firebase: RED alert at 2.5
🖼️ Emergency frame uploaded: https://res.cloudinary.com/...

[MOBILE] Mobile monitoring completed - 2 alerts sent with 30s cooldown
```

---

## ✅ **Benefits:**

1. **Real-time Monitoring:** Instant alerts for mobile crowd monitoring
2. **No Delays:** No waiting for sustained alerts like video files
3. **Location Aware:** GPS coordinates from your phone
4. **Spam Protection:** Cooldown prevents alert flooding
5. **Multi-channel:** Email + Firebase + Flutter app integration

**Perfect for real-time crowd monitoring with mobile devices!** 📱🎯
