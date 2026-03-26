# Firebase Integration Setup Guide

## 🚀 How to Connect Python Alert System with Flutter App

### **What This Does:**
When the Python crowd monitoring system detects an alert (yellow or red), it will:
1. **Send email** (as before)
2. **Send alert to Firebase** → **Appears in your Flutter app's Emergency Alerts section**

---

## 📋 **Setup Steps:**

### **Step 1: Get Firebase Service Account Key**

1. **Go to Firebase Console:** https://console.firebase.google.com
2. **Select your project** (the one used by your Flutter app)
3. **Go to Project Settings** → **Service Accounts**
4. **Click "Generate new private key"**
5. **Download the JSON file**
6. **Rename it to:** `firebase-service-account.json`
7. **Place it in your project root** (same folder as `main.py`)

### **Step 2: Install Dependencies**

```bash
pip install firebase-admin requests
```

### **Step 3: Test the Integration**

Run your alert system:
```bash
python src/features/detect_density_alert.py --video "your_video.mp4" --visualize
```

---

## 📱 **What Happens Now:**

### **When Alert Triggers:**
1. **Email sent** → You get email notification
2. **Firebase alert created** → Appears in Flutter app
3. **Video uploaded** → To Cloudinary (same as Flutter app)
4. **Real-time updates** → Flutter app shows new alerts instantly

### **In Your Flutter App:**
- **Emergency Alerts screen** will show the new alert
- **Alert title:** "RED Alert - Crowd Emergency" or "YELLOW Alert - Crowd Emergency"
- **Location:** "Camera: [video_source]"
- **Video attached** → Click to view the emergency video
- **Real-time updates** → New alerts appear automatically

---

## 🔧 **Alert Data Structure:**

The Python system sends this data to Firebase:
```json
{
  "title": "RED Alert - Crowd Emergency",
  "area": "Camera: live_camera",
  "timestamp": "2024-12-10T14:30:52Z",
  "imageUrl": "https://cloudinary.com/video_url",
  "alertType": "RED",
  "message": "SPIKE alert detected - Emergency situation",
  "source": "AI_Crowd_Monitor",
  "severity": "HIGH"
}
```

---

## ✅ **Verification:**

### **Check Console Output:**
```
✅ Firebase initialized successfully
📱 Alert sent to Firebase: RED alert at 45.2
📧 RED ALERT VIDEO EMAIL SENT: red_alert_20241210_143052.mp4
```

### **Check Flutter App:**
- Open your Flutter app
- Go to **Emergency Alerts** section
- You should see the new alert with video

---

## 🚨 **Troubleshooting:**

### **If Firebase fails to initialize:**
- Check that `firebase-service-account.json` is in the correct location
- Verify the JSON file is valid
- Make sure you have internet connection

### **If alerts don't appear in app:**
- Check Firebase console for the new documents in `alerts` collection
- Verify your Flutter app is connected to the same Firebase project
- Check app permissions and authentication

---

## 🎯 **Result:**

**Now when your Python system detects crowd emergencies, they automatically appear in your Flutter app's Emergency Alerts section with full video evidence!**
