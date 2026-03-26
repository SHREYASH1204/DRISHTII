import 'package:flutter/material.dart';
import 'alert_list_screen.dart';
import 'shell.dart';
import 'lost_found_screen.dart';
import 'missing_person_screen.dart';
import 'profile_screen.dart';

class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final ColorScheme cs = Theme.of(context).colorScheme;
    final TextTheme tt = Theme.of(context).textTheme;
    return Scaffold(
      body: CustomScrollView(
        slivers: <Widget>[
          SliverToBoxAdapter(
            child: Stack(
              children: <Widget>[
                // Gradient hero header
                Container(
                  height: 220,
                  decoration: BoxDecoration(
                    gradient: LinearGradient(
                      colors: <Color>[cs.primary, cs.primaryContainer],
                      begin: Alignment.topLeft,
                      end: Alignment.bottomRight,
                    ),
                    borderRadius: const BorderRadius.vertical(
                      bottom: Radius.circular(28),
                    ),
                  ),
                ),
                // Decorative bubbles
                Positioned(
                  top: 16,
                  right: -24,
                  child: Container(
                    width: 120,
                    height: 120,
                    decoration: BoxDecoration(
                      color: Colors.white.withOpacity(0.08),
                      shape: BoxShape.circle,
                    ),
                  ),
                ),
                SafeArea(
                  child: Padding(
                    padding: const EdgeInsets.fromLTRB(16, 20, 16, 0),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: <Widget>[
                        Row(
                          children: <Widget>[
                            CircleAvatar(
                              radius: 22,
                              backgroundColor: Colors.white.withOpacity(0.2),
                              child: const Icon(Icons.volunteer_activism,
                                  color: Colors.white),
                            ),
                            const SizedBox(width: 12),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: <Widget>[
                                  Text('Welcome',
                                      style: tt.titleMedium?.copyWith(
                                        color: Colors.white.withOpacity(0.95),
                                      )),
                                  Text('Volunteer',
                                      style: tt.headlineSmall?.copyWith(
                                        color: Colors.white,
                                        fontWeight: FontWeight.w800,
                                      )),
                                ],
                              ),
                            ),
                            // Profile button
                            Container(
                              decoration: BoxDecoration(
                                color: Colors.white.withOpacity(0.2),
                                borderRadius: BorderRadius.circular(12),
                                border: Border.all(
                                  color: Colors.white.withOpacity(0.3),
                                  width: 1,
                                ),
                              ),
                              child: IconButton(
                                onPressed: () => _openProfile(context),
                                icon: const Icon(
                                  Icons.person_rounded,
                                  color: Colors.white,
                                  size: 24,
                                ),
                                tooltip: 'Profile',
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 18),
                        Card(
                          elevation: 6,
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(16),
                          ),
                          child: Padding(
                            padding: const EdgeInsets.all(14),
                            child: Row(
                              children: <Widget>[
                                const Icon(Icons.info_outline),
                                const SizedBox(width: 10),
                                Expanded(
                                  child: Text(
                                    'Stay alert and report incidents quickly. Your actions save time.',
                                    style: tt.bodyMedium,
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ),
                        const SizedBox(height: 16),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
          SliverToBoxAdapter(
            child: Padding(
              padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: <Widget>[
                  Card(
                    elevation: 8,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(20),
                    ),
                    child: Padding(
                      padding: const EdgeInsets.all(18),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: <Widget>[
                          Text('Quick actions',
                              style: tt.titleLarge
                                  ?.copyWith(fontWeight: FontWeight.w800)),
                          const SizedBox(height: 12),
                          Row(
                            children: <Widget>[
                              _ActionCard(
                                color: cs.primaryContainer,
                                icon: Icons.notifications_active,
                                title: 'Alerts',
                                subtitle: 'View nearby alerts',
                                onTap: () => _openAlerts(context),
                              ),
                              const SizedBox(width: 12),
                              _ActionCard(
                                color: cs.tertiaryContainer,
                                icon: Icons.report,
                                title: 'Report',
                                subtitle: 'File a new report',
                                onTap: () => _openShell(context, 1),
                              ),
                            ],
                          ),
                          const SizedBox(height: 12),
                          Row(
                            children: <Widget>[
                              _ActionCard(
                                color: cs.secondaryContainer,
                                icon: Icons.chat_bubble,
                                title: 'Chat',
                                subtitle: 'Coordinate with team',
                                onTap: () => _openShell(context, 2),
                              ),
                              const SizedBox(width: 12),
                              _ActionCard(
                                color: cs.primaryContainer,
                                icon: Icons.search,
                                title: 'Lost & Found',
                                subtitle: 'Report lost items',
                                onTap: () => _openLostFound(context),
                              ),
                            ],
                          ),
                          const SizedBox(height: 12),
                          Row(
                            children: <Widget>[
                              _ActionCard(
                                color: Colors.orange.shade100,
                                icon: Icons.person_search,
                                title: 'Missing Person',
                                subtitle: 'Report missing person',
                                onTap: () => _openMissingPerson(context),
                              ),
                              const SizedBox(width: 12),
                              Expanded(
                                child: ConstrainedBox(
                                  constraints:
                                      const BoxConstraints(minHeight: 96),
                                  child: ElevatedButton.icon(
                                    style: ElevatedButton.styleFrom(
                                      backgroundColor: cs.error,
                                      foregroundColor: cs.onError,
                                      shape: RoundedRectangleBorder(
                                          borderRadius:
                                              BorderRadius.circular(16)),
                                    ),
                                    onPressed: () => _openShell(context, 0),
                                    icon: const Icon(
                                        Icons.warning_amber_outlined),
                                    label: const Text('Emergency'),
                                  ),
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 20),
                  Text('Tips',
                      style:
                          tt.titleLarge?.copyWith(fontWeight: FontWeight.w800)),
                  const SizedBox(height: 12),
                  _TipTile(
                    icon: Icons.map_outlined,
                    title: 'Know your area',
                    subtitle: 'Open Alerts to view incidents and safe routes.',
                  ),
                  const SizedBox(height: 8),
                  _TipTile(
                    icon: Icons.camera_alt_outlined,
                    title: 'Attach evidence',
                    subtitle:
                        'Add photos and precise location in your reports.',
                  ),
                  const SizedBox(height: 8),
                  _TipTile(
                    icon: Icons.share_location_outlined,
                    title: 'Share responsibly',
                    subtitle:
                        'Use Chat to coordinate, avoid sharing sensitive data.',
                  ),
                  const SizedBox(height: 24),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  void _openShell(BuildContext context, int index) {
    Navigator.of(context).push(
      MaterialPageRoute<Widget>(
        builder: (_) => VolunteerShell(initialIndex: index),
      ),
    );
  }

  void _openLostFound(BuildContext context) {
    Navigator.of(context).push(
      MaterialPageRoute<Widget>(
        builder: (_) => const LostFoundScreen(),
      ),
    );
  }

  void _openMissingPerson(BuildContext context) {
    Navigator.of(context).push(
      MaterialPageRoute<Widget>(
        builder: (_) => const MissingPersonScreen(),
      ),
    );
  }

  void _openProfile(BuildContext context) {
    Navigator.of(context).push(
      MaterialPageRoute<Widget>(
        builder: (_) => const ProfileScreen(),
      ),
    );
  }

  void _openAlerts(BuildContext context) {
    Navigator.of(context).push(
      MaterialPageRoute<Widget>(
        builder: (_) => const AlertListScreen(),
      ),
    );
  }
}

class _ActionCard extends StatelessWidget {
  const _ActionCard(
      {required this.color,
      required this.icon,
      required this.title,
      required this.subtitle,
      required this.onTap});

  final Color color;
  final IconData icon;
  final String title;
  final String subtitle;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: onTap,
        child: Container(
          constraints: const BoxConstraints(minHeight: 96),
          decoration: BoxDecoration(
            color: color,
            borderRadius: BorderRadius.circular(16),
          ),
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisAlignment: MainAxisAlignment.center,
            children: <Widget>[
              Icon(icon),
              const SizedBox(height: 8),
              Text(title, style: const TextStyle(fontWeight: FontWeight.w800)),
              Text(
                subtitle,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _HighlightCard extends StatelessWidget {
  const _HighlightCard(
      {required this.title, required this.subtitle, required this.icon});

  final String title;
  final String subtitle;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: ListTile(
        leading: CircleAvatar(child: Icon(icon)),
        title: Text(title, style: const TextStyle(fontWeight: FontWeight.w700)),
        subtitle: Text(subtitle),
      ),
    );
  }
}

class _TipTile extends StatelessWidget {
  const _TipTile(
      {required this.icon, required this.title, required this.subtitle});

  final IconData icon;
  final String title;
  final String subtitle;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: ListTile(
        leading: CircleAvatar(child: Icon(icon)),
        title: Text(title, style: const TextStyle(fontWeight: FontWeight.w700)),
        subtitle: Text(subtitle),
      ),
    );
  }
}
