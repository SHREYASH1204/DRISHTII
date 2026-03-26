import 'package:firebase_database/firebase_database.dart';
import 'package:firebase_core/firebase_core.dart';

class RTDBChatMessage {
  RTDBChatMessage({required this.text, required this.ts});
  final String text;
  final DateTime ts;

  static RTDBChatMessage fromMap(Map<Object?, Object?> m) {
    return RTDBChatMessage(
      text: (m['text'] as String?) ?? '',
      ts: DateTime.fromMillisecondsSinceEpoch((m['ts'] as int?) ?? 0),
    );
  }
}

class RealtimeChatRepository {
  RealtimeChatRepository._();
  static final RealtimeChatRepository I = RealtimeChatRepository._();

  // Provided database URL
  static const String _dbUrl =
      'https://drishti-2e6d4-default-rtdb.firebaseio.com';
  final FirebaseDatabase _db = FirebaseDatabase.instanceFor(
    app: Firebase.app(),
    databaseURL: _dbUrl,
  );

  Stream<List<RTDBChatMessage>> messages({required String sessionId}) {
    final DatabaseReference ref = _db.ref('chats/sessions/$sessionId');
    return ref.limitToLast(200).onValue.map((DatabaseEvent e) {
      final Object? raw = e.snapshot.value;
      if (raw is Map<Object?, Object?>) {
        final List<MapEntry<Object?, Object?>> entries = raw.entries.toList()
          ..sort((MapEntry<Object?, Object?> a, MapEntry<Object?, Object?> b) {
            final int at =
                ((a.value as Map<Object?, Object?>)['ts'] as int? ?? 0);
            final int bt =
                ((b.value as Map<Object?, Object?>)['ts'] as int? ?? 0);
            return at.compareTo(bt);
          });
        return entries
            .map((MapEntry<Object?, Object?> e) =>
                RTDBChatMessage.fromMap(e.value as Map<Object?, Object?>))
            .toList();
      }
      return <RTDBChatMessage>[];
    });
  }

  Future<void> send(String text, {required String sessionId}) async {
    final DatabaseReference ref = _db.ref('chats/sessions/$sessionId').push();
    await ref.set(<String, Object>{
      'text': text.trim(),
      'ts': DateTime.now().millisecondsSinceEpoch,
    });
  }

  Future<String> createSession({required String title}) async {
    final DatabaseReference ref = _db.ref('chats/sessions').push();
    final String sessionId = ref.key!;
    await ref.set(<String, Object?>{
      '_meta': <String, Object?>{
        'title': title,
        'createdAt': DateTime.now().millisecondsSinceEpoch,
      }
    });
    return sessionId;
  }

  Stream<List<Map<String, String>>> sessions() {
    final DatabaseReference ref = _db.ref('chats/sessions');
    return ref.onValue.map((DatabaseEvent e) {
      final Object? raw = e.snapshot.value;
      if (raw is Map<Object?, Object?>) {
        final List<Map<String, String>> out = <Map<String, String>>[];
        for (final MapEntry<Object?, Object?> entry in raw.entries) {
          final String id = (entry.key as String?) ?? '';
          if (id.isEmpty) continue;
          final Map<Object?, Object?> val =
              (entry.value as Map<Object?, Object?>? ?? <Object?, Object?>{});
          final Map<Object?, Object?> meta =
              (val['_meta'] as Map<Object?, Object?>? ?? <Object?, Object?>{});
          out.add(<String, String>{
            'id': id,
            'title': (meta['title'] as String?) ?? id,
          });
        }
        return out;
      }
      return <Map<String, String>>[];
    });
  }
}
