import requests
import json
import os
from datetime import datetime

class SimpleFirebaseSender:
    def __init__(self):
        # Firebase Realtime Database URL (you'll need to get this from Firebase Console)
        self.firebase_url = "https://your-project-id-default-rtdb.firebaseio.com"
        self.api_key = "your-web-api-key"  # Get from Firebase Console -> Project Settings -> General
        
    def send_alert_to_firebase(self, alert_type, video_path, timestamp, video_source, message):
        """Send alert to Firebase using REST API (simpler than Admin SDK)"""
        try:
            # Upload video to Cloudinary first
            video_url = self._upload_video_to_cloudinary(video_path)
            
            # Create alert data
            alert_data = {
                'title': f"{alert_type} Alert - Crowd Emergency",
                'area': f"Camera: {video_source}",
                'timestamp': datetime.now().isoformat(),
                'imageUrl': video_url,
                'alertType': alert_type,
                'message': message,
                'source': 'AI_Crowd_Monitor',
                'severity': 'HIGH' if alert_type == 'RED' else 'MEDIUM'
            }
            
            # Send to Firebase Realtime Database
            url = f"{self.firebase_url}/alerts.json"
            response = requests.post(url, json=alert_data)
            
            if response.status_code == 200:
                print(f"📱 Alert sent to Firebase: {alert_type} alert at {timestamp}")
                return True
            else:
                print(f"❌ Firebase upload failed: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Failed to send alert to Firebase: {e}")
            return False
    
    def _upload_video_to_cloudinary(self, video_path):
        """Upload video to Cloudinary"""
        try:
            # Same Cloudinary credentials as Flutter app
            cloud_name = 'dv2gmz2if'
            api_key = '536498252224675'
            api_secret = 'CQQLlGnmhWQG7wYcMuMzJ3YqNiU'
            
            import hashlib
            import time
            timestamp = int(time.time())
            to_sign = f'timestamp={timestamp}{api_secret}'
            signature = hashlib.sha1(to_sign.encode()).hexdigest()
            
            url = f'https://api.cloudinary.com/v1_1/{cloud_name}/video/upload'
            
            with open(video_path, 'rb') as video_file:
                files = {'file': video_file}
                data = {
                    'api_key': api_key,
                    'timestamp': str(timestamp),
                    'signature': signature,
                    'resource_type': 'video'
                }
                
                response = requests.post(url, files=files, data=data)
                
                if response.status_code == 200:
                    result = response.json()
                    return result.get('secure_url') or result.get('url')
                else:
                    print(f"❌ Cloudinary upload failed: {response.status_code}")
                    return None
                    
        except Exception as e:
            print(f"❌ Video upload failed: {e}")
            return None

# Global instance
simple_firebase_sender = SimpleFirebaseSender()
