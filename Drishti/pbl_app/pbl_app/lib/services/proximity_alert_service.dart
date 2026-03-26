import 'dart:async';
import 'dart:math';
import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:geolocator/geolocator.dart';

/// Listens to the 'proximity_alerts' Firestore collection.
/// Calls [onNearbyAlert] whenever an active alert is within [radiusM] metres
/// of the user's current location.
class ProximityAlertService {
  ProximityAlertService._();
  static final ProximityAlertService instance = ProximityAlertService._();

  final FirebaseFirestore _db = FirebaseFirestore.instance;
  StreamSubscription<QuerySnapshot<Map<String, dynamic>>>? _sub;
  final _controller =
      StreamController<Map<String, dynamic>>.broadcast();

  /// Stream of proximity alerts that are near the user.
  Stream<Map<String, dynamic>> get alerts => _controller.stream;

  // Cache: avoid firing the same alert doc twice
  final Set<String> _seen = {};

  /// Begin listening. Call once from main.dart / app init.
  Future<void> start() async {
    await _ensureLocationPermission();

    _sub = _db
        .collection('proximity_alerts')
        .where('active', isEqualTo: true)
        .orderBy('timestamp', descending: true)
        .limit(20)
        .snapshots()
        .listen(_onSnapshot, onError: (_) {});
  }

  void stop() {
    _sub?.cancel();
    _sub = null;
  }

  Future<void> _onSnapshot(
      QuerySnapshot<Map<String, dynamic>> snap) async {
    Position? pos;
    try {
      pos = await Geolocator.getCurrentPosition(
        desiredAccuracy: LocationAccuracy.high,
        timeLimit: const Duration(seconds: 5),
      );
    } catch (_) {
      // If GPS unavailable, show all alerts regardless of distance
    }

    for (final doc in snap.docs) {
      if (_seen.contains(doc.id)) continue;

      final d = doc.data();
      final alertLat = (d['lat'] as num?)?.toDouble();
      final alertLng = (d['lng'] as num?)?.toDouble();
      final radiusM  = (d['radius_m'] as num?)?.toDouble() ?? 500;

      bool nearby = true;  // default: show if no GPS
      if (pos != null && alertLat != null && alertLng != null) {
        final dist = _haversineM(pos.latitude, pos.longitude,
                                 alertLat, alertLng);
        nearby = dist <= radiusM;
      }

      if (nearby) {
        _seen.add(doc.id);
        _controller.add({...d, 'docId': doc.id});
      }
    }
  }

  Future<void> _ensureLocationPermission() async {
    LocationPermission perm = await Geolocator.checkPermission();
    if (perm == LocationPermission.denied) {
      perm = await Geolocator.requestPermission();
    }
  }

  /// Also update this user's location in Firestore every time the app
  /// calls this method (call from a periodic timer or on app resume).
  Future<void> updateUserLocation(String userId) async {
    try {
      final pos = await Geolocator.getCurrentPosition(
        desiredAccuracy: LocationAccuracy.high,
        timeLimit: const Duration(seconds: 5),
      );
      await _db.collection('user_locations').doc(userId).set({
        'lat':       pos.latitude,
        'lng':       pos.longitude,
        'updatedAt': FieldValue.serverTimestamp(),
        'userId':    userId,
      }, SetOptions(merge: true));
    } catch (_) {}
  }

  double _haversineM(
      double lat1, double lng1, double lat2, double lng2) {
    const R = 6371000.0;
    final phi1 = lat1 * pi / 180;
    final phi2 = lat2 * pi / 180;
    final dPhi = (lat2 - lat1) * pi / 180;
    final dLam = (lng2 - lng1) * pi / 180;
    final a = sin(dPhi / 2) * sin(dPhi / 2) +
        cos(phi1) * cos(phi2) * sin(dLam / 2) * sin(dLam / 2);
    return R * 2 * atan2(sqrt(a), sqrt(1 - a));
  }
}
