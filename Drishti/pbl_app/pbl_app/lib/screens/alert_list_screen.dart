import 'package:flutter/material.dart';
import '../services/alert_service.dart';

class AlertListScreen extends StatefulWidget {
  const AlertListScreen({super.key});

  @override
  State<AlertListScreen> createState() => _AlertListScreenState();
}

class _AlertListScreenState extends State<AlertListScreen> {
  List<Map<String, dynamic>> alerts = [];
  bool isLoading = true;
  Map<String, dynamic> status = {};

  @override
  void initState() {
    super.initState();
    _loadAlerts();
  }

  Future<void> _loadAlerts() async {
    setState(() => isLoading = true);
    
    try {
      final alertsData = await AlertService.getAlerts();
      final statusData = await AlertService.getStatus();
      
      setState(() {
        alerts = alertsData;
        status = statusData;
        isLoading = false;
      });
    } catch (e) {
      setState(() => isLoading = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Error loading alerts: $e')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Crowd Alerts'),
        backgroundColor: Colors.red,
        foregroundColor: Colors.white,
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh),
            onPressed: _loadAlerts,
          ),
        ],
      ),
      body: isLoading
          ? const Center(child: CircularProgressIndicator())
          : Column(
              children: [
                // Status Card
                if (status.isNotEmpty)
                  Card(
                    margin: const EdgeInsets.all(8),
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Server Status',
                            style: Theme.of(context).textTheme.titleMedium,
                          ),
                          const SizedBox(height: 8),
                          Text('Total Alerts: ${status['total_alerts'] ?? 0}'),
                          Text('Unsynced: ${status['unsynced_alerts'] ?? 0}'),
                          Text('Status: ${status['status'] ?? 'Unknown'}'),
                        ],
                      ),
                    ),
                  ),
                
                // Alerts List
                Expanded(
                  child: alerts.isEmpty
                      ? const Center(
                          child: Text('No alerts found'),
                        )
                      : ListView.builder(
                          itemCount: alerts.length,
                          itemBuilder: (context, index) {
                            final alert = alerts[index];
                            return Card(
                              margin: const EdgeInsets.symmetric(
                                horizontal: 8,
                                vertical: 4,
                              ),
                              child: ListTile(
                                leading: CircleAvatar(
                                  backgroundColor: alert['alert_type'] == 'RED'
                                      ? Colors.red
                                      : Colors.orange,
                                  child: Text(
                                    alert['alert_type'] == 'RED' ? 'R' : 'Y',
                                    style: const TextStyle(
                                      color: Colors.white,
                                      fontWeight: FontWeight.bold,
                                    ),
                                  ),
                                ),
                                title: Text(
                                  '${alert['alert_type']} Alert',
                                  style: TextStyle(
                                    fontWeight: FontWeight.bold,
                                    color: alert['alert_type'] == 'RED'
                                        ? Colors.red
                                        : Colors.orange,
                                  ),
                                ),
                                subtitle: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(alert['message'] ?? 'No message'),
                                    Text(
                                      'Time: ${alert['timestamp'] ?? 'Unknown'}',
                                      style: Theme.of(context).textTheme.bodySmall,
                                    ),
                                    if (alert['location_name'] != null)
                                      Text(
                                        'Location: ${alert['location_name']}',
                                        style: Theme.of(context).textTheme.bodySmall,
                                      ),
                                  ],
                                ),
                                trailing: const Icon(Icons.arrow_forward_ios),
                                onTap: () {
                                  // Navigate to alert details
                                  _showAlertDetails(alert);
                                },
                              ),
                            );
                          },
                        ),
                ),
              ],
            ),
    );
  }

  void _showAlertDetails(Map<String, dynamic> alert) {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: Text('${alert['alert_type']} Alert Details'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Message: ${alert['message'] ?? 'No message'}'),
            const SizedBox(height: 8),
            Text('Time: ${alert['timestamp'] ?? 'Unknown'}'),
            if (alert['location_name'] != null) ...[
              const SizedBox(height: 8),
              Text('Location: ${alert['location_name']}'),
            ],
            if (alert['lat'] != null && alert['lng'] != null) ...[
              const SizedBox(height: 8),
              Text('Coordinates: ${alert['lat']}, ${alert['lng']}'),
            ],
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Close'),
          ),
        ],
      ),
    );
  }
}




