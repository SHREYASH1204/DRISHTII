import 'dart:io';

import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:http/http.dart' as http;
import 'package:crypto/crypto.dart';
import 'dart:convert';

class AlertRecord {
  AlertRecord({
    required this.id,
    required this.title,
    required this.area,
    required this.timestamp,
    required this.imageUrl,
    this.lat,
    this.lng,
  });

  final String id;
  final String title;
  final String area;
  final DateTime timestamp;
  final String? imageUrl;
  final double? lat;
  final double? lng;

  static AlertRecord fromDoc(DocumentSnapshot<Map<String, dynamic>> d) {
    final Map<String, dynamic>? data = d.data();
    final Timestamp ts = data?['timestamp'] as Timestamp? ?? Timestamp.now();
    return AlertRecord(
      id: d.id,
      title: data?['title'] as String? ?? 'Alert',
      area: data?['area'] as String? ?? '-',
      timestamp: ts.toDate(),
      imageUrl: data?['imageUrl'] as String?,
      lat: (data?['lat'] as num?)?.toDouble(),
      lng: (data?['lng'] as num?)?.toDouble(),
    );
  }
}

class AlertsRepository {
  AlertsRepository._();
  static final AlertsRepository I = AlertsRepository._();

  final FirebaseFirestore _db = FirebaseFirestore.instance;
  static const String _cloudName = 'dv2gmz2if';
  static const String _apiKey = '536498252224675';
  static const String _apiSecret = 'CQQLlGnmhWQG7wYcMuMzJ3YqNiU';

  Stream<List<AlertRecord>> alertsStream() {
    return _db
        .collection('alerts')
        .orderBy('timestamp', descending: true)
        .snapshots()
        .map((QuerySnapshot<Map<String, dynamic>> snap) =>
            snap.docs.map(AlertRecord.fromDoc).toList());
  }

  Future<void> createAlert({
    required String title,
    required String area,
    required DateTime timestamp,
    File? imageFile,
    double? lat,
    double? lng,
  }) async {
    String? imageUrl;
    if (imageFile != null) {
      imageUrl = await _uploadToCloudinary(imageFile);
    }
    await _db.collection('alerts').add(<String, dynamic>{
      'title': title,
      'area': area,
      'timestamp': Timestamp.fromDate(timestamp),
      'imageUrl': imageUrl,
      'lat': lat,
      'lng': lng,
    });
  }

  Future<void> createReport({
    required String title,
    required String severity,
    required String desc,
    File? imageFile,
  }) async {
    String? imageUrl;
    if (imageFile != null) {
      imageUrl = await _uploadToCloudinary(imageFile);
    }
    await _db.collection('reports').add(<String, dynamic>{
      'title': title,
      'severity': severity,
      'desc': desc,
      'timestamp': Timestamp.fromDate(DateTime.now()),
      'imageUrl': imageUrl,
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
