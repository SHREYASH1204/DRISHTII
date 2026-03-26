import firebase_admin
from firebase_admin import credentials, firestore
import os
import json
from datetime import datetime
import requests

class FirebaseAlertSender:
    def __init__(self):
        # Initialize Firebase Admin SDK
        self.db = None
        self._initialize_firebase()
    
    def _initialize_firebase(self):
        """Initialize Firebase connection"""
        try:
            # Check if Firebase is already initialized
            if not firebase_admin._apps:
                # You'll need to download your Firebase service account key
                # and place it in the project root as 'firebase-service-account.json'
                if os.path.exists('firebase-service-account.json'):
                    cred = credentials.Certificate('firebase-service-account.json')
                    firebase_admin.initialize_app(cred)
                    self.db = firestore.client()
                    print("[OK] Firebase initialized successfully")
                else:
                    print("[WARNING] Firebase service account key not found. Alerts will only be sent via email.")
                    print("   To enable Firebase alerts, download your service account key and save as 'firebase-service-account.json'")
            else:
                self.db = firestore.client()
                print("[OK] Firebase already initialized")
        except Exception as e:
            print(f"[ERROR] Firebase initialization failed: {e}")
            print("   Alerts will only be sent via email")
    
    def send_alert_to_firebase(self, alert_type, video_path, timestamp, video_source, message, lat=None, lng=None, location_name=None):
        """Send alert to Firebase Firestore with location support"""
        if not self.db:
            print("⚠️ Firebase not available - skipping Firebase alert")
            return False
        try:
            # Extract a frame from the video and upload as image
            image_url = self._extract_and_upload_frame(video_path, alert_type)
            # Format location for Firestore
            location_display = location_name if location_name else f"Camera: {video_source}"
            alert_data = {
                'title': f"{alert_type} Alert - Crowd Emergency",
                'area': location_display,
                'timestamp': firestore.SERVER_TIMESTAMP,
                'imageUrl': image_url,  # Frame image URL
                'lat': lat,
                'lng': lng,
                'location_name': location_name,
                'camera_source': video_source,
                'alert_type': alert_type,
                'message': message
            }
            # Add to Firestore
            doc_ref = self.db.collection('alerts').add(alert_data)
            print(f"📱 Alert sent to Firebase: {alert_type} alert at {timestamp}")
            if image_url:
                print(f"🖼️ Emergency frame uploaded: {image_url}")
            return True
        except Exception as e:
            print(f"❌ Failed to send alert to Firebase: {e}")
            return False
    
    def _extract_and_upload_frame(self, video_path, alert_type):
        """Extract a frame from video and upload as image to Cloudinary"""
        try:
            import cv2
            import tempfile
            
            # Extract a frame from the middle of the video
            cap = cv2.VideoCapture(video_path)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            middle_frame = frame_count // 2
            
            cap.set(cv2.CAP_PROP_POS_FRAMES, middle_frame)
            ret, frame = cap.read()
            cap.release()
            
            if not ret:
                print("❌ Could not extract frame from video")
                return None
            
            # Save frame as temporary image
            with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as temp_file:
                cv2.imwrite(temp_file.name, frame)
                temp_image_path = temp_file.name
            
            # Upload image to Cloudinary
            image_url = self._upload_image_to_cloudinary(temp_image_path)
            
            # Clean up temporary file
            import os
            os.unlink(temp_image_path)
            
            return image_url
            
        except Exception as e:
            print(f"❌ Frame extraction failed: {e}")
            return None
    
    def _upload_image_to_cloudinary(self, image_path):
        """Upload image to Cloudinary (same credentials as Flutter app)"""
        try:
            # Same Cloudinary credentials as in the Flutter app
            cloud_name = 'dv2gmz2if'
            api_key = '536498252224675'
            api_secret = 'CQQLlGnmhWQG7wYcMuMzJ3YqNiU'
            
            # Generate signature
            import hashlib
            import time
            timestamp = int(time.time())
            to_sign = f'timestamp={timestamp}{api_secret}'
            signature = hashlib.sha1(to_sign.encode()).hexdigest()
            
            # Upload image
            url = f'https://api.cloudinary.com/v1_1/{cloud_name}/image/upload'
            
            with open(image_path, 'rb') as image_file:
                files = {'file': image_file}
                data = {
                    'api_key': api_key,
                    'timestamp': str(timestamp),
                    'signature': signature
                }
                
                response = requests.post(url, files=files, data=data)
                
                if response.status_code == 200:
                    result = response.json()
                    return result.get('secure_url') or result.get('url')
                else:
                    print(f"❌ Cloudinary upload failed: {response.status_code}")
                    return None
                    
        except Exception as e:
            print(f"❌ Image upload failed: {e}")
            return None

# Global instance
firebase_sender = FirebaseAlertSender()
