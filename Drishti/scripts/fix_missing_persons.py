"""
fix_missing_persons_force.py
-----------------------------
Force-sets `found = False` on ALL documents in 'missing_persons'.
Also prints current values so you can see what's in there.
"""

import firebase_admin
from firebase_admin import credentials, firestore
import os

if not firebase_admin._apps:
    if os.path.exists('firebase-service-account.json'):
        cred = credentials.Certificate('firebase-service-account.json')
        firebase_admin.initialize_app(cred)
    else:
        raise FileNotFoundError("firebase-service-account.json not found.")

db   = firestore.client()
docs = list(db.collection('missing_persons').stream())

if not docs:
    print("⚠️  No documents found in 'missing_persons' collection.")
else:
    print(f"Found {len(docs)} document(s):\n")
    for doc in docs:
        data = doc.to_dict()
        name      = data.get('name', '(unnamed)')
        image_url = data.get('imageUrl', '(no imageUrl)')
        found_val = data.get('found', '(MISSING)')
        print(f"  Doc ID : {doc.id}")
        print(f"  Name   : {name}")
        print(f"  found  : {found_val}  →  will set to False")
        print(f"  imageUrl: {image_url[:80]}...")
        print()
        doc.reference.update({'found': False})

    print(f"✅ Done — set found=False on all {len(docs)} document(s).")
