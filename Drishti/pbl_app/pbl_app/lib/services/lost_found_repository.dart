import 'dart:io';

import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:http/http.dart' as http;
import 'package:crypto/crypto.dart';
import 'dart:convert';

class LostFoundRecord {
  LostFoundRecord({
    required this.id,
    required this.title,
    required this.description,
    required this.location,
    required this.contactInfo,
    required this.timestamp,
    required this.type, // 'lost' or 'found'
    this.imageUrl,
    this.lat,
    this.lng,
  });

  final String id;
  final String title;
  final String description;
  final String location;
  final String contactInfo;
  final DateTime timestamp;
  final String type; // 'lost' or 'found'
  final String? imageUrl;
  final double? lat;
  final double? lng;

  static LostFoundRecord fromDoc(DocumentSnapshot<Map<String, dynamic>> d) {
    final Map<String, dynamic>? data = d.data();
    final Timestamp ts = data?['timestamp'] as Timestamp? ?? Timestamp.now();
    return LostFoundRecord(
      id: d.id,
      title: data?['title'] as String? ?? 'Item',
      description: data?['description'] as String? ?? '',
      location: data?['location'] as String? ?? '',
      contactInfo: data?['contactInfo'] as String? ?? '',
      timestamp: ts.toDate(),
      type: data?['type'] as String? ?? 'lost',
      imageUrl: data?['imageUrl'] as String?,
      lat: (data?['lat'] as num?)?.toDouble(),
      lng: (data?['lng'] as num?)?.toDouble(),
    );
  }
}

class LostFoundRepository {
  LostFoundRepository._();
  static final LostFoundRepository I = LostFoundRepository._();

  final FirebaseFirestore _db = FirebaseFirestore.instance;
  static const String _cloudName = 'dv2gmz2if';
  static const String _apiKey = '536498252224675';
  static const String _apiSecret = 'CQQLlGnmhWQG7wYcMuMzJ3YqNiU';

  Stream<List<LostFoundRecord>> lostFoundStream() {
    return _db
        .collection('lost_found')
        .orderBy('timestamp', descending: true)
        .snapshots()
        .map((QuerySnapshot<Map<String, dynamic>> snap) =>
            snap.docs.map(LostFoundRecord.fromDoc).toList());
  }

  Stream<List<LostFoundRecord>> lostItemsStream() {
    return _db
        .collection('lost_found')
        .where('type', isEqualTo: 'lost')
        .snapshots()
        .map((QuerySnapshot<Map<String, dynamic>> snap) {
      final List<LostFoundRecord> records =
          snap.docs.map(LostFoundRecord.fromDoc).toList();
      // Sort in memory to avoid composite index requirement
      records.sort((a, b) => b.timestamp.compareTo(a.timestamp));
      return records;
    });
  }

  Stream<List<LostFoundRecord>> foundItemsStream() {
    return _db
        .collection('lost_found')
        .where('type', isEqualTo: 'found')
        .snapshots()
        .map((QuerySnapshot<Map<String, dynamic>> snap) {
      final List<LostFoundRecord> records =
          snap.docs.map(LostFoundRecord.fromDoc).toList();
      // Sort in memory to avoid composite index requirement
      records.sort((a, b) => b.timestamp.compareTo(a.timestamp));
      return records;
    });
  }

  Future<void> createLostFound({
    required String title,
    required String description,
    required String location,
    required String contactInfo,
    required String type, // 'lost' or 'found'
    File? imageFile,
    double? lat,
    double? lng,
  }) async {
    String? imageUrl;
    if (imageFile != null) {
      imageUrl = await _uploadToCloudinary(imageFile);
    }
    await _db.collection('lost_found').add(<String, dynamic>{
      'title': title,
      'description': description,
      'location': location,
      'contactInfo': contactInfo,
      'type': type,
      'timestamp': Timestamp.fromDate(DateTime.now()),
      'imageUrl': imageUrl,
      'lat': lat,
      'lng': lng,
    });
  }

  Future<String?> _uploadToCloudinary(File file) async {
    try {
      final int ts = DateTime.now().millisecondsSinceEpoch ~/ 1000;
      final String toSign = 'timestamp=' + ts.toString() + _apiSecret;
      final String signature = sha1.convert(utf8.encode(toSign)).toString();
      final Uri uri = Uri.parse(
          'https://api.cloudinary.com/v1_1/' + _cloudName + '/image/upload');
      final http.MultipartRequest req = http.MultipartRequest('POST', uri)
        ..fields['api_key'] = _apiKey
        ..fields['timestamp'] = ts.toString()
        ..fields['signature'] = signature
        ..files.add(await http.MultipartFile.fromPath('file', file.path));
      final http.StreamedResponse resp = await req.send();
      if (resp.statusCode >= 200 && resp.statusCode < 300) {
        final String body = await resp.stream.bytesToString();
        final Map<String, dynamic> jsonMap =
            json.decode(body) as Map<String, dynamic>;
        return (jsonMap['secure_url'] as String?) ??
            (jsonMap['url'] as String?);
      }
      return null;
    } catch (_) {
      return null;
    }
  }
}
