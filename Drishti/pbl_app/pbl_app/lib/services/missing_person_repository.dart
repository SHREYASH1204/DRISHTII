import 'dart:io';

import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:http/http.dart' as http;
import 'package:crypto/crypto.dart';
import 'dart:convert';

class MissingPersonRecord {
  MissingPersonRecord({
    required this.id,
    required this.name,
    required this.age,
    required this.description,
    required this.lastSeenLocation,
    required this.lastSeenTime,
    required this.contactInfo,
    required this.timestamp,
    this.imageUrl,
    this.lat,
    this.lng,
  });

  final String id;
  final String name;
  final String age;
  final String description;
  final String lastSeenLocation;
  final DateTime lastSeenTime;
  final String contactInfo;
  final DateTime timestamp;
  final String? imageUrl;
  final double? lat;
  final double? lng;

  static MissingPersonRecord fromDoc(DocumentSnapshot<Map<String, dynamic>> d) {
    final Map<String, dynamic>? data = d.data();
    final Timestamp ts = data?['timestamp'] as Timestamp? ?? Timestamp.now();
    final Timestamp lastSeenTs =
        data?['lastSeenTime'] as Timestamp? ?? Timestamp.now();
    return MissingPersonRecord(
      id: d.id,
      name: data?['name'] as String? ?? 'Unknown',
      age: data?['age'] as String? ?? '',
      description: data?['description'] as String? ?? '',
      lastSeenLocation: data?['lastSeenLocation'] as String? ?? '',
      lastSeenTime: lastSeenTs.toDate(),
      contactInfo: data?['contactInfo'] as String? ?? '',
      timestamp: ts.toDate(),
      imageUrl: data?['imageUrl'] as String?,
      lat: (data?['lat'] as num?)?.toDouble(),
      lng: (data?['lng'] as num?)?.toDouble(),
    );
  }
}

class MissingPersonRepository {
  MissingPersonRepository._();
  static final MissingPersonRepository I = MissingPersonRepository._();

  final FirebaseFirestore _db = FirebaseFirestore.instance;
  static const String _cloudName = 'dv2gmz2if';
  static const String _apiKey = '536498252224675';
  static const String _apiSecret = 'CQQLlGnmhWQG7wYcMuMzJ3YqNiU';

  Stream<List<MissingPersonRecord>> missingPersonsStream() {
    return _db
        .collection('missing_persons')
        .orderBy('timestamp', descending: true)
        .snapshots()
        .map((QuerySnapshot<Map<String, dynamic>> snap) =>
            snap.docs.map(MissingPersonRecord.fromDoc).toList());
  }

  Future<void> createMissingPerson({
    required String name,
    required String age,
    required String description,
    required String lastSeenLocation,
    required DateTime lastSeenTime,
    required String contactInfo,
    File? imageFile,
    double? lat,
    double? lng,
  }) async {
    String? imageUrl;
    if (imageFile != null) {
      imageUrl = await _uploadToCloudinary(imageFile);
    }
    await _db.collection('missing_persons').add(<String, dynamic>{
      'name': name,
      'age': age,
      'description': description,
      'lastSeenLocation': lastSeenLocation,
      'lastSeenTime': Timestamp.fromDate(lastSeenTime),
      'contactInfo': contactInfo,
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
