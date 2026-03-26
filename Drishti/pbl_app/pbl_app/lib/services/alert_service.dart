import 'dart:convert';
import 'package:http/http.dart' as http;

class AlertService {
  // Use your PC's LAN IP address
  static const String baseUrl = 'http://10.121.205.233:5000/api';
  
  // Get all alerts from local server
  static Future<List<Map<String, dynamic>>> getAlerts() async {
    try {
      final response = await http.get(
        Uri.parse('$baseUrl/alerts'),
        headers: {'Content-Type': 'application/json'},
      );
      
      if (response.statusCode == 200) {
        final data = json.decode(response.body);
        return List<Map<String, dynamic>>.from(data['alerts'] ?? []);
      } else {
        throw Exception('Failed to load alerts: ${response.statusCode}');
      }
    } catch (e) {
      print('Error fetching alerts: $e');
      return [];
    }
  }
  
  // Get server status
  static Future<Map<String, dynamic>> getStatus() async {
    try {
      final response = await http.get(Uri.parse('$baseUrl/status'));
      if (response.statusCode == 200) {
        return json.decode(response.body);
      }
    } catch (e) {
      print('Error fetching status: $e');
    }
    return {};
  }
  
  // Get specific alert
  static Future<Map<String, dynamic>?> getAlert(int id) async {
    try {
      final response = await http.get(Uri.parse('$baseUrl/alerts/$id'));
      if (response.statusCode == 200) {
        return json.decode(response.body);
      }
    } catch (e) {
      print('Error fetching alert $id: $e');
    }
    return null;
  }
}




