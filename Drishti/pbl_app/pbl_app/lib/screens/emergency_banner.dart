import 'dart:async';
import 'package:flutter/material.dart';
import '../services/proximity_alert_service.dart';

/// Wraps any widget and overlays a full-screen emergency banner
/// when a nearby proximity alert fires.
///
/// Usage — wrap your MaterialApp or root widget:
///   child: EmergencyBannerWrapper(child: MyApp())
class EmergencyBannerWrapper extends StatefulWidget {
  const EmergencyBannerWrapper({super.key, required this.child});
  final Widget child;

  @override
  State<EmergencyBannerWrapper> createState() => _EmergencyBannerWrapperState();
}

class _EmergencyBannerWrapperState extends State<EmergencyBannerWrapper>
    with TickerProviderStateMixin {
  Map<String, dynamic>? _alert;
  StreamSubscription? _sub;
  late AnimationController _pulse;
  late Animation<double> _pulseAnim;

  @override
  void initState() {
    super.initState();

    _pulse = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 600),
    )..repeat(reverse: true);

    _pulseAnim = Tween<double>(begin: 0.85, end: 1.0).animate(
      CurvedAnimation(parent: _pulse, curve: Curves.easeInOut),
    );

    _sub = ProximityAlertService.instance.alerts.listen((alert) {
      if (!mounted) return;
      setState(() => _alert = alert);
    });
  }

  @override
  void dispose() {
    _sub?.cancel();
    _pulse.dispose();
    super.dispose();
  }

  void _dismiss() => setState(() => _alert = null);

  @override
  Widget build(BuildContext context) {
    return Stack(
      children: [
        widget.child,
        if (_alert != null) _buildBanner(_alert!),
      ],
    );
  }

  Widget _buildBanner(Map<String, dynamic> alert) {
    final type     = alert['alert_type'] as String? ?? 'RED';
    final msg      = alert['message']    as String? ?? 'Emergency alert nearby';
    final location = alert['location_name'] as String? ?? 'Your area';

    final bool isFire = msg.toLowerCase().contains('fire') ||
        msg.toLowerCase().contains('evacuat');
    final emoji = isFire ? '🔥' : (type == 'RED' ? '🚨' : '⚠️');
    final title = isFire
        ? 'FIRE — EVACUATE NOW'
        : (type == 'RED' ? 'STAMPEDE RISK — MOVE AWAY' : 'CROWD DANGER NEARBY');

    final Color bg = const Color(0xFF1a0000);
    final Color accent = type == 'RED' ? const Color(0xFFef4444) : const Color(0xFFf97316);

    return Material(
      color: Colors.transparent,
      child: AnimatedBuilder(
        animation: _pulseAnim,
        builder: (_, __) => Container(
          color: bg.withOpacity(0.97),
          child: SafeArea(
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                // Pulsing icon
                Transform.scale(
                  scale: _pulseAnim.value,
                  child: Container(
                    width: 110,
                    height: 110,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      color: accent.withOpacity(0.15),
                      border: Border.all(color: accent, width: 3),
                    ),
                    child: Center(
                      child: Text(emoji,
                          style: const TextStyle(fontSize: 52)),
                    ),
                  ),
                ),
                const SizedBox(height: 28),

                // Title
                Text(title,
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      color: accent,
                      fontSize: 22,
                      fontWeight: FontWeight.w900,
                      letterSpacing: 0.5,
                    )),
                const SizedBox(height: 12),

                // Location pill
                Container(
                  margin: const EdgeInsets.symmetric(horizontal: 32),
                  padding: const EdgeInsets.symmetric(
                      horizontal: 16, vertical: 6),
                  decoration: BoxDecoration(
                    color: accent.withOpacity(0.12),
                    borderRadius: BorderRadius.circular(99),
                    border: Border.all(color: accent.withOpacity(0.4)),
                  ),
                  child: Text('📍 $location',
                      style: TextStyle(
                          color: accent,
                          fontWeight: FontWeight.w600,
                          fontSize: 14)),
                ),
                const SizedBox(height: 20),

                // Message
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 32),
                  child: Text(
                    msg.split('\n').last,    // last line is the action
                    textAlign: TextAlign.center,
                    style: const TextStyle(
                      color: Colors.white70,
                      fontSize: 15,
                      height: 1.5,
                    ),
                  ),
                ),
                const SizedBox(height: 36),

                // Instructions row
                _InstructionRow(
                    icon: Icons.directions_run, text: 'Move away from crowd'),
                _InstructionRow(
                    icon: Icons.people_alt_outlined,
                    text: 'Follow volunteer instructions'),
                _InstructionRow(
                    icon: Icons.self_improvement, text: 'Stay calm'),

                const SizedBox(height: 40),

                // Acknowledge button
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 32),
                  child: SizedBox(
                    width: double.infinity,
                    height: 52,
                    child: FilledButton(
                      style: FilledButton.styleFrom(
                        backgroundColor: accent,
                        foregroundColor: Colors.white,
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(14),
                        ),
                      ),
                      onPressed: _dismiss,
                      child: const Text('I UNDERSTAND — DISMISS',
                          style: TextStyle(
                              fontWeight: FontWeight.w800,
                              letterSpacing: 0.5)),
                    ),
                  ),
                ),
                const SizedBox(height: 16),
                TextButton(
                  onPressed: _dismiss,
                  child: const Text('Dismiss (stay aware)',
                      style: TextStyle(color: Colors.white38)),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _InstructionRow extends StatelessWidget {
  const _InstructionRow({required this.icon, required this.text});
  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.symmetric(horizontal: 48, vertical: 4),
        child: Row(
          children: [
            Icon(icon, color: Colors.white54, size: 20),
            const SizedBox(width: 10),
            Text(text,
                style: const TextStyle(color: Colors.white70, fontSize: 14)),
          ],
        ),
      );
}
