#!/usr/bin/env python3
"""
Mobile API Server for Offline Crowd Detection Alerts
This server provides REST API endpoints for mobile apps to access offline alerts
"""

import sqlite3
import json
import os
from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
import datetime

app = Flask(__name__)
CORS(app)  # Enable CORS for mobile app access

# Database file
LOCAL_DB_FILE = "offline_mobile_alerts.db"

def get_db_connection():
    """Get database connection"""
    conn = sqlite3.connect(LOCAL_DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/api/alerts', methods=['GET'])
def get_alerts():
    """Get all alerts for mobile app"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get alerts ordered by most recent first
        cursor.execute('''
            SELECT * FROM mobile_alerts 
            ORDER BY created_at DESC
        ''')
        
        alerts = []
        for row in cursor.fetchall():
            alert = {
                'id': row['id'],
                'alert_type': row['alert_type'],
                'timestamp': row['timestamp'],
                'video_path': row['video_path'],
                'message': row['message'],
                'location_name': row['location_name'],
                'lat': row['lat'],
                'lng': row['lng'],
                'synced': bool(row['synced']),
                'created_at': row['created_at']
            }
            alerts.append(alert)
        
        conn.close()
        return jsonify({
            'success': True,
            'alerts': alerts,
            'count': len(alerts)
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/alerts/<int:alert_id>', methods=['GET'])
def get_alert(alert_id):
    """Get specific alert by ID"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM mobile_alerts WHERE id = ?
        ''', (alert_id,))
        
        row = cursor.fetchone()
        if not row:
            return jsonify({
                'success': False,
                'error': 'Alert not found'
            }), 404
        
        alert = {
            'id': row['id'],
            'alert_type': row['alert_type'],
            'timestamp': row['timestamp'],
            'video_path': row['video_path'],
            'message': row['message'],
            'location_name': row['location_name'],
            'lat': row['lat'],
            'lng': row['lng'],
            'synced': bool(row['synced']),
            'created_at': row['created_at']
        }
        
        conn.close()
        return jsonify({
            'success': True,
            'alert': alert
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/alerts/<int:alert_id>/video', methods=['GET'])
def get_alert_video(alert_id):
    """Get video file for specific alert"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT video_path FROM mobile_alerts WHERE id = ?
        ''', (alert_id,))
        
        row = cursor.fetchone()
        if not row:
            return jsonify({
                'success': False,
                'error': 'Alert not found'
            }), 404
        
        video_path = row['video_path']
        if not os.path.exists(video_path):
            return jsonify({
                'success': False,
                'error': 'Video file not found'
            }), 404
        
        conn.close()
        return send_file(video_path, as_attachment=True)
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/firebase/cache', methods=['GET'])
def get_firebase_cache():
    """Get Firebase cache data for offline sync"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT fc.*, ma.alert_type, ma.timestamp, ma.message, ma.location_name, ma.lat, ma.lng
            FROM firebase_cache fc
            JOIN mobile_alerts ma ON fc.alert_id = ma.id
            WHERE fc.synced = 0
            ORDER BY fc.created_at DESC
        ''')
        
        cache_data = []
        for row in cursor.fetchall():
            firebase_data = json.loads(row['firebase_data'])
            cache_data.append({
                'id': row['id'],
                'alert_id': row['alert_id'],
                'firebase_data': firebase_data,
                'created_at': row['created_at']
            })
        
        conn.close()
        return jsonify({
            'success': True,
            'cache': cache_data,
            'count': len(cache_data)
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/firebase/sync/<int:cache_id>', methods=['POST'])
def mark_synced(cache_id):
    """Mark Firebase cache entry as synced"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE firebase_cache SET synced = 1 WHERE id = ?
        ''', (cache_id,))
        
        conn.commit()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': 'Marked as synced'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/status', methods=['GET'])
def get_status():
    """Get server status"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Count total alerts
        cursor.execute('SELECT COUNT(*) FROM mobile_alerts')
        total_alerts = cursor.fetchone()[0]
        
        # Count unsynced alerts
        cursor.execute('SELECT COUNT(*) FROM firebase_cache WHERE synced = 0')
        unsynced_alerts = cursor.fetchone()[0]
        
        conn.close()
        
        return jsonify({
            'success': True,
            'status': 'online',
            'total_alerts': total_alerts,
            'unsynced_alerts': unsynced_alerts,
            'timestamp': datetime.datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/alerts/recent', methods=['GET'])
def get_recent_alerts():
    """Get recent alerts (last 24 hours)"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get alerts from last 24 hours
        yesterday = datetime.datetime.now() - datetime.timedelta(hours=24)
        cursor.execute('''
            SELECT * FROM mobile_alerts 
            WHERE created_at >= ?
            ORDER BY created_at DESC
        ''', (yesterday.isoformat(),))
        
        alerts = []
        for row in cursor.fetchall():
            alert = {
                'id': row['id'],
                'alert_type': row['alert_type'],
                'timestamp': row['timestamp'],
                'video_path': row['video_path'],
                'message': row['message'],
                'location_name': row['location_name'],
                'lat': row['lat'],
                'lng': row['lng'],
                'created_at': row['created_at']
            }
            alerts.append(alert)
        
        conn.close()
        return jsonify({
            'success': True,
            'alerts': alerts,
            'count': len(alerts)
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/run/missing_persons', methods=['POST'])
def run_missing_persons():
    """Trigger the missing person script"""
    import subprocess
    import os
    try:
        env = os.environ.copy()
        env.pop('WERKZEUG_SERVER_FD', None)
        env.pop('WERKZEUG_RUN_MAIN', None)
        
        cmd = 'python src/features/detect_missing_person.py --video "cam1=sample_videos/video.mp4" --video "cam2=sample_videos/video long.mp4" --video "cam3=sample_videos/dadar 2.mp4" --visualize'
        subprocess.Popen(cmd, shell=True, env=env)
        return jsonify({'success': True, 'message': 'Missing person detection started'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/run/density_alert', methods=['POST'])
def run_density():
    """Trigger the density alert script in web stream mode"""
    import subprocess
    import os
    try:
        env = os.environ.copy()
        env.pop('WERKZEUG_SERVER_FD', None)
        env.pop('WERKZEUG_RUN_MAIN', None)
        
        cmd = 'python src/features/detect_density_alert.py --video "cam1=sample_videos/video.mp4" --video "cam2=sample_videos/video long.mp4" --video "cam3=sample_videos/dadar 2.mp4" --web_stream'
        subprocess.Popen(cmd, shell=True, env=env)
        return jsonify({'success': True, 'message': 'Density web-stream initiated on port 5001'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == '__main__':
    print("=" * 60)
    print("MOBILE API SERVER FOR OFFLINE CROWD DETECTION")
    print("=" * 60)
    print("Starting server on http://localhost:5000")
    print("Available endpoints:")
    print("  GET  /api/alerts          - Get all alerts")
    print("  GET  /api/alerts/<id>     - Get specific alert")
    print("  GET  /api/alerts/<id>/video - Download alert video")
    print("  GET  /api/firebase/cache  - Get Firebase cache data")
    print("  POST /api/firebase/sync/<id> - Mark as synced")
    print("  GET  /api/status          - Get server status")
    print("  GET  /api/alerts/recent   - Get recent alerts (24h)")
    print("=" * 60)
    
    app.run(host='0.0.0.0', port=5000, debug=True)




