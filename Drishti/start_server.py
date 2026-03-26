#!/usr/bin/env python3
"""
Start the Mobile API Server for Offline Crowd Detection Alerts
This script starts the Flask server that serves alerts to the mobile app
"""
import os
import sys

# Check if database exists
if not os.path.exists("offline_mobile_alerts.db"):
    print("[WARNING] Database file 'offline_mobile_alerts.db' not found!")
    print("          Alerts will be created when detection runs.")
    print()

# Import and run the Flask app
try:
    from mobile_api_server import app
    import socket
    
    # Get local IP address for display
    hostname = socket.gethostname()
    try:
        local_ip = socket.gethostbyname(hostname)
    except:
        local_ip = "localhost"
    
    print("=" * 70)
    print("🚀 MOBILE API SERVER FOR OFFLINE CROWD DETECTION")
    print("=" * 70)
    print(f"📍 Server starting on:")
    print(f"   - Local:   http://localhost:5000")
    print(f"   - Network: http://{local_ip}:5000")
    print()
    print("📱 Available endpoints:")
    print("   GET  /api/alerts          - Get all alerts")
    print("   GET  /api/alerts/<id>     - Get specific alert")
    print("   GET  /api/alerts/<id>/video - Download alert video")
    print("   GET  /api/firebase/cache  - Get Firebase cache data")
    print("   POST /api/firebase/sync/<id> - Mark as synced")
    print("   GET  /api/status          - Get server status")
    print("   GET  /api/alerts/recent   - Get recent alerts (24h)")
    print()
    print("💡 Update your Flutter app's baseUrl to:")
    print(f"   http://{local_ip}:5000/api")
    print()
    print("=" * 70)
    print("🟢 Server is running... Press CTRL+C to stop")
    print("=" * 70)
    print()
    
    # Run the Flask app
    app.run(host='0.0.0.0', port=5000, debug=True)
    
except ImportError as e:
    print(f"[ERROR] Failed to import mobile_api_server: {e}")
    print("        Make sure Flask is installed: pip install flask flask-cors")
    sys.exit(1)
except KeyboardInterrupt:
    print("\n\n[INFO] Server stopped by user")
    sys.exit(0)
except Exception as e:
    print(f"[ERROR] Server failed to start: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

