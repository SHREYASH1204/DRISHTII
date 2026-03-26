import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:firebase_auth/firebase_auth.dart';

/// Manages user profiles in the 'users' Firestore collection.
/// Each document: users/{uid} = { uid, email, name, phone, lat, lng, updatedAt }
///
/// The 'phone' field is what Python reads to send proximity SMS alerts.
class UserService {
  UserService._();
  static final UserService instance = UserService._();

  final FirebaseFirestore _db = FirebaseFirestore.instance;
  final FirebaseAuth _auth = FirebaseAuth.instance;

  String? get currentUid => _auth.currentUser?.uid;

  // ── Create / update profile after signup ────────────────────────────────
  Future<void> createProfile({
    required String phone,
    String? name,
  }) async {
    final uid = currentUid;
    if (uid == null) return;
    final user = _auth.currentUser!;
    await _db.collection('users').doc(uid).set({
      'uid':       uid,
      'email':     user.email ?? '',
      'name':      name ?? user.displayName ?? '',
      'phone':     phone,
      'lat':       null,
      'lng':       null,
      'updatedAt': FieldValue.serverTimestamp(),
    }, SetOptions(merge: true));
  }

  // ── Get current user's profile ──────────────────────────────────────────
  Future<Map<String, dynamic>?> getProfile() async {
    final uid = currentUid;
    if (uid == null) return null;
    final doc = await _db.collection('users').doc(uid).get();
    return doc.data();
  }

  // ── Update phone number ─────────────────────────────────────────────────
  Future<void> updatePhone(String phone) async {
    final uid = currentUid;
    if (uid == null) return;
    await _db.collection('users').doc(uid).set(
      {'phone': phone, 'updatedAt': FieldValue.serverTimestamp()},
      SetOptions(merge: true),
    );
  }

  // ── Update GPS location (called by ProximityAlertService periodically) ──
  Future<void> updateLocation(double lat, double lng) async {
    final uid = currentUid;
    if (uid == null) return;
    await _db.collection('users').doc(uid).set({
      'lat':       lat,
      'lng':       lng,
      'updatedAt': FieldValue.serverTimestamp(),
    }, SetOptions(merge: true));
  }

  // ── Stream of this user's profile (for profile screen) ─────────────────
  Stream<Map<String, dynamic>?> profileStream() {
    final uid = currentUid;
    if (uid == null) return const Stream.empty();
    return _db
        .collection('users')
        .doc(uid)
        .snapshots()
        .map((s) => s.data());
  }
}
