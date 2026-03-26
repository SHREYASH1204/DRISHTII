import 'package:flutter/material.dart';
import '../services/mock_service.dart';
import 'alerts_map_screen.dart';
import 'package:image_picker/image_picker.dart';
import 'dart:io';
import 'package:cloud_firestore/cloud_firestore.dart';
import '../services/alerts_repository.dart';
import 'package:geolocator/geolocator.dart';
import 'package:geocoding/geocoding.dart' as geocoding;

class AlertsScreen extends StatelessWidget {
  const AlertsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final ColorScheme cs = Theme.of(context).colorScheme;
    final TextTheme tt = Theme.of(context).textTheme;

    return Scaffold(
      body: CustomScrollView(
        slivers: <Widget>[
          SliverAppBar(
            expandedHeight: 120,
            floating: false,
            pinned: true,
            backgroundColor: cs.primary,
            foregroundColor: cs.onPrimary,
            flexibleSpace: FlexibleSpaceBar(
              title: const Text('Emergency Alerts'),
              background: Container(
                decoration: BoxDecoration(
                  gradient: LinearGradient(
                    colors: <Color>[cs.primary, cs.primaryContainer],
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                  ),
                ),
                child: const Center(
                  child: Icon(Icons.warning_amber_rounded,
                      size: 48, color: Colors.white70),
                ),
              ),
            ),
            actions: <Widget>[
              IconButton(
                icon: const Icon(Icons.map_outlined),
                tooltip: 'View on map',
                onPressed: () {
                  if (context.mounted) {
                    Navigator.of(context).push(
                      MaterialPageRoute<Widget>(
                        builder: (_) => const AlertsMapScreen(),
                      ),
                    );
                  }
                },
              ),
            ],

          ),
          SliverToBoxAdapter(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Card(
                elevation: 4,
                shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(16)),
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: TextField(
                    decoration: InputDecoration(
                      hintText: 'Search alerts...',
                      prefixIcon: const Icon(Icons.search),
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(12),
                        borderSide: BorderSide.none,
                      ),
                      filled: true,
                      fillColor: cs.surfaceVariant.withOpacity(0.3),
                    ),
                    onChanged: (String _) {},
                  ),
                ),
              ),
            ),
          ),
          SliverPadding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            sliver: StreamBuilder<QuerySnapshot<Map<String, dynamic>>>(
              stream: FirebaseFirestore.instance
                  .collection('alerts')
                  .orderBy('timestamp', descending: true)
                  .snapshots(),
              builder: (
                BuildContext context,
                AsyncSnapshot<QuerySnapshot<Map<String, dynamic>>> snap,
              ) {
                // Still waiting for first data
                if (snap.connectionState == ConnectionState.waiting) {
                  return const SliverToBoxAdapter(
                    child: Padding(
                      padding: EdgeInsets.only(top: 80),
                      child: Center(child: CircularProgressIndicator()),
                    ),
                  );
                }
                // Firestore index missing or other error — try unordered fallback
                if (snap.hasError) {
                  return SliverToBoxAdapter(
                    child: _FirebaseAlertsFallback(cs: cs, tt: tt),
                  );
                }
                final List<AlertRecord> data =
                    snap.data!.docs.map(AlertRecord.fromDoc).toList();
                if (data.isEmpty) {
                  return SliverToBoxAdapter(
                    child: Padding(
                      padding: const EdgeInsets.only(top: 80),
                      child: Center(
                        child: Column(
                          children: <Widget>[
                            Icon(Icons.check_circle_outline,
                                size: 64, color: Colors.green),
                            const SizedBox(height: 16),
                            Text('No alerts found', style: tt.titleMedium),
                            const SizedBox(height: 8),
                            Text('All clear! No emergency alerts at the moment.',
                                style: tt.bodyMedium
                                    ?.copyWith(color: Colors.grey[600])),
                          ],
                        ),
                      ),
                    ),
                  );
                }
                return SliverList(
                  delegate: SliverChildBuilderDelegate(
                    (BuildContext context, int index) {
                      final AlertRecord a = data[index];
                      return _buildAlertCard(context, a, cs, tt);
                    },
                    childCount: data.length,
                  ),
                );
              },
            ),
          ),

        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => _openCreateAlert(context),
        icon: const Icon(Icons.add_alert_outlined),
        label: const Text('New Alert'),
        backgroundColor: cs.error,
        foregroundColor: cs.onError,
      ),
    );
  }

  Widget _buildAlertCard(
      BuildContext context, AlertRecord a, ColorScheme cs, TextTheme tt) {

    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      elevation: 2,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: () => _showDetailFirestore(context, a),
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Row(
            children: <Widget>[
              Container(
                width: 60,
                height: 60,
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(12),
                  color: cs.errorContainer,
                ),
                child: a.imageUrl != null
                    ? ClipRRect(
                        borderRadius: BorderRadius.circular(12),
                        child: Image.network(
                          a.imageUrl!,
                          fit: BoxFit.cover,
                          errorBuilder: (_, __, ___) => Icon(
                            Icons.warning_amber_rounded,
                            color: cs.error,
                            size: 32,
                          ),
                        ),
                      )
                    : Icon(
                        Icons.warning_amber_rounded,
                        color: cs.error,
                        size: 32,
                      ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: <Widget>[
                    Text(
                      a.title,
                      style:
                          tt.titleMedium?.copyWith(fontWeight: FontWeight.bold),
                    ),
                    const SizedBox(height: 4),
                    Row(
                      children: <Widget>[
                        Icon(Icons.location_on,
                            size: 16, color: cs.onSurfaceVariant),
                        const SizedBox(width: 4),
                        Expanded(
                          child: Text(
                            a.area,
                            style: tt.bodyMedium
                                ?.copyWith(color: cs.onSurfaceVariant),
                            overflow: TextOverflow.ellipsis,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 4),
                    Row(
                      children: <Widget>[
                        Icon(Icons.access_time,
                            size: 16, color: cs.onSurfaceVariant),
                        const SizedBox(width: 4),
                        Text(
                          '${a.timestamp.hour.toString().padLeft(2, '0')}:${a.timestamp.minute.toString().padLeft(2, '0')}',
                          style: tt.bodySmall
                              ?.copyWith(color: cs.onSurfaceVariant),
                        ),
                        const Spacer(),
                        Icon(Icons.chevron_right, color: cs.onSurfaceVariant),
                      ],
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  void _showDetail(BuildContext context, AlertItem a) {
    showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      builder: (BuildContext context) => Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: <Widget>[
            Text(a.title,
                style:
                    const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
            const SizedBox(height: 8),
            Text(a.subtitle),
            const SizedBox(height: 8),
            Text('Time: ${a.ts.toLocal()}'),
            const SizedBox(height: 16),
            FilledButton.icon(
              icon: const Icon(Icons.navigation_outlined),
              label: const Text('Navigate'),
              onPressed: () => Navigator.pop(context),
            )
          ],
        ),
      ),
    );
  }

  void _showDetailFirestore(BuildContext context, AlertRecord a) {
    showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      builder: (BuildContext context) => Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: <Widget>[
            Text(a.title,
                style:
                    const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
            const SizedBox(height: 8),
            Text(a.area),
            const SizedBox(height: 8),
            Text('Time: ${a.timestamp.toLocal()}'),
            if (a.imageUrl != null) ...<Widget>[
              const SizedBox(height: 12),
              ClipRRect(
                borderRadius: BorderRadius.circular(12),
                child:
                    Image.network(a.imageUrl!, height: 160, fit: BoxFit.cover),
              )
            ],
          ],
        ),
      ),
    );
  }

  Future<void> _openCreateAlert(BuildContext context) async {
    final TextEditingController titleCtrl = TextEditingController();
    final TextEditingController areaCtrl = TextEditingController();
    DateTime ts = DateTime.now();
    File? pickedImage;
    final ImagePicker picker = ImagePicker();
    double? lat;
    double? lng;

    Future<void> fillLocation() async {
      final bool serviceEnabled = await Geolocator.isLocationServiceEnabled();
      if (!serviceEnabled) {
        return;
      }
      LocationPermission perm = await Geolocator.checkPermission();
      if (perm == LocationPermission.denied ||
          perm == LocationPermission.deniedForever) {
        perm = await Geolocator.requestPermission();
      }
      if (perm == LocationPermission.denied ||
          perm == LocationPermission.deniedForever) {
        return;
      }
      try {
        Position? pos;
        try {
          pos = await Geolocator.getCurrentPosition(
                  desiredAccuracy: LocationAccuracy.high)
              .timeout(const Duration(seconds: 5));
        } catch (_) {
          pos = await Geolocator.getLastKnownPosition();
        }
        if (pos == null) return;
        lat = pos.latitude;
        lng = pos.longitude;
        final List<geocoding.Placemark> places =
            await geocoding.placemarkFromCoordinates(lat!, lng!);
        if (places.isEmpty) return;
        final geocoding.Placemark pm = places.first;
        areaCtrl.text = <String?>[
          pm.subLocality,
          pm.locality,
          pm.administrativeArea
        ].where((String? s) => (s ?? '').isNotEmpty).cast<String>().join(', ');
      } catch (_) {
        // ignore failures
      }
    }

    bool _inited = false;
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      builder: (BuildContext context) {
        return Padding(
          padding: EdgeInsets.only(
            left: 16,
            right: 16,
            top: 16,
            bottom: MediaQuery.of(context).viewInsets.bottom + 16,
          ),
          child: StatefulBuilder(
            builder:
                (BuildContext context, void Function(void Function()) setSt) {
              if (!_inited) {
                _inited = true;
                Future<void>.microtask(() async {
                  await fillLocation();
                  setSt(() {});
                });
              }
              return SingleChildScrollView(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: <Widget>[
                    const Text('Create Alert',
                        style: TextStyle(
                            fontSize: 18, fontWeight: FontWeight.w700)),
                    const SizedBox(height: 12),
                    TextField(
                      controller: titleCtrl,
                      decoration: const InputDecoration(
                        labelText: 'Title (e.g., Fire/Smoke)',
                        prefixIcon: Icon(Icons.title_outlined),
                      ),
                    ),
                    const SizedBox(height: 12),
                    TextField(
                      controller: areaCtrl,
                      decoration: const InputDecoration(
                        labelText: 'Area/Zone',
                        prefixIcon: Icon(Icons.map_outlined),
                      ),
                    ),
                    const SizedBox(height: 12),
                    Row(
                      children: <Widget>[
                        const Icon(Icons.access_time),
                        const SizedBox(width: 8),
                        Text('${ts.toLocal()}'),
                        const Spacer(),
                        TextButton(
                          onPressed: () async {
                            // default to now
                            ts = DateTime.now();
                            final DateTime? d = await showDatePicker(
                              context: context,
                              firstDate: DateTime(2020),
                              lastDate: DateTime(2100),
                              initialDate: ts,
                            );
                            if (d != null) {
                              final TimeOfDay? t = await showTimePicker(
                                context: context,
                                initialTime: TimeOfDay.fromDateTime(ts),
                              );
                              if (t != null) {
                                setSt(() {
                                  ts = DateTime(
                                      d.year, d.month, d.day, t.hour, t.minute);
                                });
                              }
                            }
                          },
                          child: const Text('Change time'),
                        ),
                      ],
                    ),
                    const SizedBox(height: 12),
                    InkWell(
                      onTap: () async {
                        // On tap, prefill area/time and open camera
                        setSt(() => ts = DateTime.now());
                        await fillLocation();
                        final XFile? x = await picker.pickImage(
                            source: ImageSource.camera,
                            imageQuality: 85,
                            preferredCameraDevice: CameraDevice.rear);
                        if (x != null) {
                          setSt(() => pickedImage = File(x.path));
                        }
                      },
                      borderRadius: BorderRadius.circular(12),
                      child: Container(
                        height: 160,
                        decoration: BoxDecoration(
                          borderRadius: BorderRadius.circular(12),
                          color: Theme.of(context).colorScheme.surfaceVariant,
                        ),
                        child: pickedImage == null
                            ? const Center(child: Text('Tap to click photo'))
                            : ClipRRect(
                                borderRadius: BorderRadius.circular(12),
                                child:
                                    Image.file(pickedImage!, fit: BoxFit.cover),
                              ),
                      ),
                    ),
                    const SizedBox(height: 16),
                    SizedBox(
                      width: double.infinity,
                      child: FilledButton.icon(
                        icon: const Icon(Icons.cloud_upload_outlined),
                        label: const Text('Upload alert'),
                        onPressed: () async {
                          if (titleCtrl.text.trim().isEmpty ||
                              areaCtrl.text.trim().isEmpty) {
                            ScaffoldMessenger.of(context).showSnackBar(
                              const SnackBar(
                                  content: Text('Please fill title and area')),
                            );
                            return;
                          }
                          await AlertsRepository.I.createAlert(
                            title: titleCtrl.text.trim(),
                            area: areaCtrl.text.trim(),
                            timestamp: ts,
                            imageFile: pickedImage,
                            lat: lat,
                            lng: lng,
                          );
                          if (context.mounted) Navigator.of(context).pop();
                        },
                      ),
                    ),
                  ],
                ),
              );
            },
          ),
        );
      },
    );
  }
}

// ---------------------------------------------------------------------------
// Fallback: fetch without orderBy (no index needed), sort in Dart
// ---------------------------------------------------------------------------
class _FirebaseAlertsFallback extends StatelessWidget {
  const _FirebaseAlertsFallback({required this.cs, required this.tt});
  final ColorScheme cs;
  final TextTheme tt;

  @override
  Widget build(BuildContext context) {
    return StreamBuilder<QuerySnapshot<Map<String, dynamic>>>(
      stream: FirebaseFirestore.instance
          .collection('alerts')
          .snapshots(),          // no orderBy — no index needed
      builder: (context, snap) {
        if (snap.connectionState == ConnectionState.waiting) {
          return const Padding(
            padding: EdgeInsets.only(top: 80),
            child: Center(child: CircularProgressIndicator()),
          );
        }
        if (snap.hasError || !snap.hasData) {
          return Padding(
            padding: const EdgeInsets.only(top: 80),
            child: Center(
              child: Column(
                children: [
                  Icon(Icons.cloud_off, size: 64, color: cs.error),
                  const SizedBox(height: 16),
                  Text('Could not load alerts', style: tt.titleMedium),
                  const SizedBox(height: 8),
                  Text('Check your internet connection',
                      style: tt.bodyMedium?.copyWith(color: Colors.grey[600])),
                ],
              ),
            ),
          );
        }
        // Sort locally newest-first
        final docs = snap.data!.docs.toList()
          ..sort((a, b) {
            final ta = (a.data()['timestamp'] as Timestamp?)?.seconds ?? 0;
            final tb = (b.data()['timestamp'] as Timestamp?)?.seconds ?? 0;
            return tb.compareTo(ta);
          });

        if (docs.isEmpty) {
          return Padding(
            padding: const EdgeInsets.only(top: 80),
            child: Center(
              child: Column(
                children: [
                  const Icon(Icons.check_circle_outline,
                      size: 64, color: Colors.green),
                  const SizedBox(height: 16),
                  Text('No alerts found', style: tt.titleMedium),
                  const SizedBox(height: 8),
                  Text('All clear! No emergency alerts.',
                      style: tt.bodyMedium?.copyWith(color: Colors.grey[600])),
                ],
              ),
            ),
          );
        }

        return Column(
          children: docs.map((doc) {
            final d = doc.data();
            final ts = (d['timestamp'] as Timestamp?)?.toDate() ?? DateTime.now();
            return Card(
              margin: const EdgeInsets.only(bottom: 12),
              elevation: 2,
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
              child: ListTile(
                leading: Container(
                  width: 48, height: 48,
                  decoration: BoxDecoration(
                    borderRadius: BorderRadius.circular(10),
                    color: cs.errorContainer,
                  ),
                  child: d['imageUrl'] != null
                      ? ClipRRect(
                          borderRadius: BorderRadius.circular(10),
                          child: Image.network(d['imageUrl'] as String,
                              fit: BoxFit.cover,
                              errorBuilder: (_, __, ___) =>
                                  Icon(Icons.warning_amber_rounded, color: cs.error)),
                        )
                      : Icon(Icons.warning_amber_rounded, color: cs.error),
                ),
                title: Text(
                  d['title'] as String? ?? 'Alert',
                  style: const TextStyle(fontWeight: FontWeight.bold),
                ),
                subtitle: Text(
                  '${d['area'] ?? ''} · ${ts.hour.toString().padLeft(2, '0')}:${ts.minute.toString().padLeft(2, '0')}',
                ),
                trailing: Icon(Icons.chevron_right, color: cs.onSurfaceVariant),
              ),
            );
          }).toList(),
        );
      },
    );
  }
}
