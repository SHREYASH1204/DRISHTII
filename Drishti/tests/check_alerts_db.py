#!/usr/bin/env python3
"""Quick script to check alerts in the database"""
import sqlite3
import json

LOCAL_DB_FILE = "offline_mobile_alerts.db"

try:
    conn = sqlite3.connect(LOCAL_DB_FILE)
    cursor = conn.cursor()
    
    # Count total alerts
    cursor.execute('SELECT COUNT(*) FROM mobile_alerts')
    total = cursor.fetchone()[0]
    print(f"Total alerts in database: {total}")
    
    # Get recent alerts
    cursor.execute('''
        SELECT id, alert_type, timestamp, message, location_name, created_at 
        FROM mobile_alerts 
        ORDER BY id DESC 
        LIMIT 10
    ''')
    
    alerts = cursor.fetchall()
    if alerts:
        print(f"\nRecent alerts (showing {len(alerts)}):")
        for alert in alerts:
            print(f"  ID: {alert[0]}, Type: {alert[1]}, Time: {alert[2]}")
            print(f"    Message: {alert[3][:60]}...")
            print(f"    Location: {alert[4]}, Created: {alert[5]}")
            print()
    else:
        print("\nNo alerts found in database")
    
    # Check Firebase cache
    cursor.execute('SELECT COUNT(*) FROM firebase_cache WHERE synced = 0')
    unsynced = cursor.fetchone()[0]
    print(f"Unsynced alerts in cache: {unsynced}")
    
    conn.close()
    
except Exception as e:
    print(f"Error checking database: {e}")
    import traceback
    traceback.print_exc()

