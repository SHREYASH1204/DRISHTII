import 'package:flutter/material.dart';
import 'alerts_screen.dart';
import 'report_screen.dart';
import 'chat_screen.dart';
import 'lost_found_screen.dart';
import 'missing_person_screen.dart';

class VolunteerShell extends StatefulWidget {
  const VolunteerShell({super.key, this.initialIndex = 0});

  final int initialIndex;

  @override
  State<VolunteerShell> createState() => _VolunteerShellState();
}

class _VolunteerShellState extends State<VolunteerShell> {
  late int _currentIndex = widget.initialIndex;

  final List<Widget> _screens = const <Widget>[
    AlertsScreen(),
    ReportScreen(),
    ChatScreen(),
    LostFoundScreen(),
    MissingPersonScreen(),
  ];

  final List<NavigationDestination> _destinations =
      const <NavigationDestination>[
    NavigationDestination(
        icon: Icon(Icons.notifications_outlined),
        selectedIcon: Icon(Icons.notifications_rounded),
        label: 'Alerts'),
    NavigationDestination(
        icon: Icon(Icons.report_gmailerrorred_outlined),
        selectedIcon: Icon(Icons.report_problem_rounded),
        label: 'Report'),
    NavigationDestination(
        icon: Icon(Icons.chat_bubble_outline),
        selectedIcon: Icon(Icons.chat_bubble_rounded),
        label: 'Chat'),
    NavigationDestination(
        icon: Icon(Icons.search_outlined),
        selectedIcon: Icon(Icons.search_rounded),
        label: 'Lost & Found'),
    NavigationDestination(
        icon: Icon(Icons.person_search_outlined),
        selectedIcon: Icon(Icons.person_search_rounded),
        label: 'Missing Person'),
  ];

  @override
  Widget build(BuildContext context) {
    final ColorScheme cs = Theme.of(context).colorScheme;

    return Scaffold(
      body: _screens[_currentIndex],
      bottomNavigationBar: Container(
        decoration: BoxDecoration(
          boxShadow: <BoxShadow>[
            BoxShadow(
              color: Colors.black.withOpacity(0.1),
              blurRadius: 8,
              offset: const Offset(0, -2),
            ),
          ],
        ),
        child: NavigationBar(
          selectedIndex: _currentIndex,
          destinations: _destinations,
          backgroundColor: cs.surface,
          indicatorColor: cs.primaryContainer,
          surfaceTintColor: cs.surfaceTint,
          shadowColor: cs.shadow,
          onDestinationSelected: (int idx) {
            setState(() {
              _currentIndex = idx;
            });
          },
        ),
      ),
    );
  }
}
