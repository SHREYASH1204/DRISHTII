import 'package:flutter/material.dart';
import 'package:flutter_osm_plugin/flutter_osm_plugin.dart' as osm;
import 'package:cloud_firestore/cloud_firestore.dart';
import '../services/alerts_repository.dart';

class AlertsMapScreen extends StatefulWidget {
  const AlertsMapScreen(
      {super.key,
      this.records = const <AlertRecord>[]});

  final List<AlertRecord> records;


  @override
  State<AlertsMapScreen> createState() => _AlertsMapScreenState();
}

class _AlertsMapScreenState extends State<AlertsMapScreen> {
  late final osm.MapController controller = osm.MapController(
    initPosition: osm.GeoPoint(latitude: 19.0760, longitude: 72.8777),
  );

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Alerts Map')),
      body: StreamBuilder<QuerySnapshot<Map<String, dynamic>>>(
        stream: FirebaseFirestore.instance
            .collection('alerts')
            .orderBy('timestamp', descending: true)
            .snapshots(),
        builder: (
          BuildContext context,
          AsyncSnapshot<QuerySnapshot<Map<String, dynamic>>> snap,
        ) {
          final List<AlertRecord> recs = snap.hasData
              ? snap.data!.docs.map(AlertRecord.fromDoc).toList()
              : <AlertRecord>[];
          Future<void>.microtask(() => _plotMarkers(recs));
          return osm.OSMFlutter(
            controller: controller,
            osmOption: osm.OSMOption(
              showZoomController: true,
              zoomOption: const osm.ZoomOption(initZoom: 12),
              enableRotationByGesture: true,
            ),
          );
        },
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: () => _plotMarkers(const <AlertRecord>[]),
        child: const Icon(Icons.my_location),
      ),
    );
  }

  Future<void> _plotMarkers(List<AlertRecord> records) async {
    // clear markers if needed: flutter_osm_plugin lacks a single clear call in some versions
    // Removed dummy/mock markers; only plot real Firestore alerts
    final Iterable<AlertRecord> src =
        records.isNotEmpty ? records : widget.records;
    for (final AlertRecord r
        in src.where((AlertRecord r) => r.lat != null && r.lng != null)) {
      await controller
          .addMarker(osm.GeoPoint(latitude: r.lat!, longitude: r.lng!));
    }
    final AlertRecord? first = src.firstWhere(
      (AlertRecord r) => r.lat != null && r.lng != null,
      orElse: () => (widget.records.isNotEmpty
          ? widget.records.first
          : (records.isNotEmpty
              ? records.first
              : AlertRecord(
                  id: '',
                  title: '',
                  area: '',
                  timestamp: DateTime.now(),
                  imageUrl: null))),
    );
    if (first != null && first.lat != null && first.lng != null) {
      await controller.goToLocation(
          osm.GeoPoint(latitude: first.lat!, longitude: first.lng!));
    }
  }
}
