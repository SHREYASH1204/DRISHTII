"""
add_emergency_contact.py
========================
Add phone numbers to the 'emergency_contacts' Firebase collection.
People in this list receive SMS alerts when a RED/ORANGE alert fires
within PROXIMITY_RADIUS_M metres of their stored location.

Usage
-----
  python add_emergency_contact.py --name "Shrey" --phone "+919876543210" --lat 19.017 --lng 72.842
  python add_emergency_contact.py --name "Volunteer Gate A" --phone "+919999000001"

If --lat/--lng are omitted the contact gets all alerts regardless of distance.
"""

import argparse
import firebase_admin
from firebase_admin import credentials, firestore
import os

def get_db():
    if not firebase_admin._apps:
        cred = credentials.Certificate('firebase-service-account.json')
        firebase_admin.initialize_app(cred)
    return firestore.client()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--name',  required=True,  help='Contact name')
    parser.add_argument('--phone', required=True,  help='Phone in E.164 format: +919876543210')
    parser.add_argument('--lat',   type=float, default=None)
    parser.add_argument('--lng',   type=float, default=None)
    parser.add_argument('--list',  action='store_true', help='List all contacts and exit')
    parser.add_argument('--delete', help='Delete contact by document ID')
    args = parser.parse_args()

    db = get_db()
    col = db.collection('emergency_contacts')

    if args.list:
        print("\n📋 Emergency Contacts:\n")
        for doc in col.stream():
            d = doc.to_dict()
            gps = f"({d.get('lat')}, {d.get('lng')})" if d.get('lat') else "No GPS (gets all alerts)"
            print(f"  [{doc.id}] {d.get('name')} — {d.get('phone')} — {gps}")
        return

    if args.delete:
        col.document(args.delete).delete()
        print(f"✅ Deleted contact {args.delete}")
        return

    doc = {
        'name':  args.name,
        'phone': args.phone,
        'lat':   args.lat,
        'lng':   args.lng,
    }
    ref = col.add(doc)
    print(f"\n✅ Added contact '{args.name}' ({args.phone})")
    print(f"   Document ID: {ref[1].id}")
    if args.lat:
        print(f"   GPS: {args.lat}, {args.lng} — will only receive alerts within 500m")
    else:
        print("   No GPS — will receive ALL alerts regardless of location")

if __name__ == '__main__':
    main()
