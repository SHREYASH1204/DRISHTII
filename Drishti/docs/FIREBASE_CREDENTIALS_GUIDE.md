# 🔥 Firebase Credentials Setup Guide

## **Problem:** Python script can't connect to Firebase
**Solution:** Get Firebase credentials from your existing Flutter project

---

## 📋 **Step-by-Step Instructions:**

### **Step 1: Find Your Firebase Project**
1. **Go to:** https://console.firebase.google.com
2. **Look for your project** (the one your Flutter app uses)
3. **Click on the project name**

### **Step 2: Get Project ID**
1. **Click gear icon (⚙️)** → **Project Settings**
2. **Copy the "Project ID"** (you'll need this)

### **Step 3: Get Web API Key**
1. **In Project Settings** → **General tab**
2. **Scroll down to "Your apps"**
3. **Find your web app** (or create one if needed)
4. **Copy the "Web API Key"**

### **Step 4: Get Service Account Key (Recommended)**
1. **In Project Settings** → **Service Accounts tab**
2. **Click "Generate new private key"**
3. **Download the JSON file**
4. **Rename to:** `firebase-service-account.json`
5. **Place in project root** (same folder as `main.py`)

---

## 🚀 **Quick Test (Without Service Account):**

### **Option 1: Use Simple Firebase Sender**
I've created a simpler version that uses Firebase REST API instead of Admin SDK.

### **Option 2: Get Service Account Key (Recommended)**
This is the proper way and will work with your existing Flutter app.

---

## 🔧 **What You Need:**

### **From Firebase Console:**
- ✅ **Project ID** (e.g., `my-project-12345`)
- ✅ **Web API Key** (e.g., `AIzaSyC...`)
- ✅ **Service Account Key** (JSON file)

### **Current Status:**
- ❌ **Service Account Key:** Not found
- ✅ **Email System:** Working
- ✅ **Video Recording:** Working
- ❌ **Firebase Integration:** Needs credentials

---

## 📱 **After Setup:**

Once you have the credentials, the Python script will:
1. **Send email** ✅ (already working)
2. **Send alert to Firebase** ✅ (will work after setup)
3. **Appear in Flutter app** ✅ (will work after setup)

---

## 🎯 **Next Steps:**

1. **Get Firebase credentials** (follow steps above)
2. **Place `firebase-service-account.json` in project root**
3. **Run the script again**
4. **Check your Flutter app** for new alerts

---

## ❓ **Need Help?**

If you can't find your Firebase project:
1. **Check your Flutter app's `android/app/google-services.json`**
2. **Look for `project_id` in that file**
3. **Use that project ID in Firebase Console**

**The project ID in `google-services.json` is your Firebase project!**
