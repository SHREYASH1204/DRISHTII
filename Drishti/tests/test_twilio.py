"""Quick Twilio SMS test — no Firebase needed."""
import os
from twilio.rest import Client
from dotenv import load_dotenv

# Load secrets
load_dotenv()

SID     = os.getenv('TWILIO_SID')
TOKEN   = os.getenv('TWILIO_TOKEN')
MSG_SID = os.getenv('TWILIO_MESSAGING_SID')

# ← put your verified phone number here
TO = input("Enter destination phone number (E.164, e.g. +919876543210): ").strip()

client = Client(SID, TOKEN)
msg = client.messages.create(
    body                 = "🚨 DRISHTI TEST — Proximity alert system working! Crowd emergency simulation at Dadar Station.",
    messaging_service_sid = MSG_SID,
    to                   = TO,
)
print(f"✅ SMS sent! SID={msg.sid}  status={msg.status}")
