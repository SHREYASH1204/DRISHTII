import 'dart:async';

import 'package:shared_preferences/shared_preferences.dart';

class AlertItem {
  AlertItem(this.title, this.subtitle, this.ts);
  final String title;
  final String subtitle;
  final DateTime ts;
}

class GeoAlertItem extends AlertItem {
  GeoAlertItem(String title, String subtitle, DateTime ts, this.lat, this.lng)
      : super(title, subtitle, ts);
  final double lat;
  final double lng;
}

class ChatMessage {
  ChatMessage(this.text, this.ts, {this.me = false});
  final String text;
  final DateTime ts;
  final bool me;
}

class MockService {
  MockService._();
  static final MockService I = MockService._();

  final StreamController<List<AlertItem>> _alerts =
      StreamController<List<AlertItem>>.broadcast();
  final StreamController<List<ChatMessage>> _chat =
      StreamController<List<ChatMessage>>.broadcast();

  List<AlertItem> _alertState = <AlertItem>[
    // Replace with backend-provided precise coordinates in production
    GeoAlertItem('Fire risk - Zone A', 'Near Somaiya Vidyavihar',
        DateTime.now().subtract(const Duration(minutes: 8)), 19.0726, 72.9006),
    GeoAlertItem('Smoke reported - Zone B', 'Sion area',
        DateTime.now().subtract(const Duration(hours: 1)), 19.0413, 72.8656),
  ];

  final List<ChatMessage> _chatState = <ChatMessage>[
    ChatMessage('Welcome to Volunteer Chat!',
        DateTime.now().subtract(const Duration(minutes: 10))),
  ];

  Stream<List<AlertItem>> alerts() {
    Future<void>.delayed(
        const Duration(milliseconds: 10), () => _alerts.add(_alertState));
    return _alerts.stream;
  }

  Stream<List<ChatMessage>> chat() {
    Future<void>.delayed(
        const Duration(milliseconds: 10), () => _chat.add(_chatState));
    return _chat.stream;
  }

  void refreshAlerts() {
    _alertState = List<AlertItem>.from(_alertState)
      ..insert(
          0,
          GeoAlertItem('New alert - ${DateTime.now().minute}',
              'Updated location', DateTime.now(), 19.0760, 72.8777));
    _alerts.add(_alertState);
  }

  void sendChat(String text) {
    if (text.trim().isEmpty) return;
    _chatState.add(ChatMessage(text.trim(), DateTime.now(), me: true));
    _chat.add(_chatState);
    // echo bot
    Future<void>.delayed(const Duration(seconds: 1), () {
      _chatState.add(ChatMessage('Ack: ${text.trim()}', DateTime.now()));
      _chat.add(_chatState);
    });
  }

  Future<void> saveReport(
      {required String title,
      required String severity,
      required String desc}) async {
    final SharedPreferences prefs = await SharedPreferences.getInstance();
    final List<String> items = prefs.getStringList('reports') ?? <String>[];
    items.add('$title|$severity|${DateTime.now().toIso8601String()}');
    await prefs.setStringList('reports', items);
  }

  Future<void> setNotificationEnabled(bool v) async {
    final SharedPreferences prefs = await SharedPreferences.getInstance();
    await prefs.setBool('notif', v);
  }

  Future<bool> getNotificationEnabled() async {
    final SharedPreferences prefs = await SharedPreferences.getInstance();
    return prefs.getBool('notif') ?? true;
  }
}
