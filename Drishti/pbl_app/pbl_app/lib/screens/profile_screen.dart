import 'package:flutter/material.dart';
import 'package:firebase_auth/firebase_auth.dart';
import '../services/mock_service.dart';
import '../services/auth_service.dart';
import '../services/user_service.dart';

class ProfileScreen extends StatefulWidget {
  const ProfileScreen({super.key});

  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {

  Future<void> _editPhone(BuildContext ctx, String? current) async {
    final ctrl = TextEditingController(text: current ?? '');
    await showModalBottomSheet<void>(
      context: ctx,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (_) => Padding(
        padding: EdgeInsets.only(
          bottom: MediaQuery.of(ctx).viewInsets.bottom + 24,
          left: 24, right: 24, top: 24,
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('Emergency SMS number',
                style: TextStyle(fontSize: 18, fontWeight: FontWeight.w800)),
            const SizedBox(height: 4),
            const Text('You will receive an SMS if stampede or fire is detected near you.',
                style: TextStyle(color: Colors.grey, fontSize: 13)),
            const SizedBox(height: 16),
            TextField(
              controller: ctrl,
              keyboardType: TextInputType.phone,
              autofocus: true,
              decoration: const InputDecoration(
                labelText: 'Phone (E.164 format)',
                hintText: '+919876543210',
                prefixIcon: Icon(Icons.phone_outlined),
              ),
            ),
            const SizedBox(height: 16),
            SizedBox(
              width: double.infinity,
              height: 48,
              child: FilledButton(
                onPressed: () async {
                  final phone = ctrl.text.trim();
                  if (phone.isNotEmpty) {
                    await UserService.instance.updatePhone(phone);
                  }
                  if (ctx.mounted) Navigator.of(ctx).pop();
                },
                child: const Text('Save'),
              ),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final ColorScheme cs = Theme.of(context).colorScheme;
    final TextTheme tt = Theme.of(context).textTheme;
    final User? user = FirebaseAuth.instance.currentUser;

    return Scaffold(
      body: CustomScrollView(
        slivers: <Widget>[
          // Custom App Bar with gradient
          SliverAppBar(
            expandedHeight: 200,
            floating: false,
            pinned: true,
            backgroundColor: cs.primary,
            foregroundColor: cs.onPrimary,
            flexibleSpace: FlexibleSpaceBar(
              title: const Text('Profile'),
              background: Container(
                decoration: BoxDecoration(
                  gradient: LinearGradient(
                    colors: <Color>[cs.primary, cs.primaryContainer],
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                  ),
                ),
                child: const Center(
                  child: Icon(Icons.person_rounded,
                      size: 64, color: Colors.white70),
                ),
              ),
            ),
          ),

          // Profile content
          SliverToBoxAdapter(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                children: <Widget>[
                  // User info card
                  Card(
                    elevation: 6,
                    shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(20)),
                    child: Padding(
                      padding: const EdgeInsets.all(24),
                      child: Column(
                        children: <Widget>[
                          // Avatar
                          Container(
                            width: 100,
                            height: 100,
                            decoration: BoxDecoration(
                              shape: BoxShape.circle,
                              gradient: LinearGradient(
                                colors: <Color>[
                                  cs.primary,
                                  cs.primaryContainer
                                ],
                                begin: Alignment.topLeft,
                                end: Alignment.bottomRight,
                              ),
                              boxShadow: <BoxShadow>[
                                BoxShadow(
                                  color: cs.primary.withOpacity(0.3),
                                  blurRadius: 20,
                                  offset: const Offset(0, 10),
                                ),
                              ],
                            ),
                            child: user?.photoURL != null
                                ? ClipOval(
                                    child: Image.network(
                                      user!.photoURL!,
                                      fit: BoxFit.cover,
                                      errorBuilder: (_, __, ___) => Icon(
                                        Icons.person_rounded,
                                        size: 50,
                                        color: cs.onPrimary,
                                      ),
                                    ),
                                  )
                                : Icon(
                                    Icons.person_rounded,
                                    size: 50,
                                    color: cs.onPrimary,
                                  ),
                          ),
                          const SizedBox(height: 20),

                          // User name
                          Text(
                            user?.displayName ?? 'Volunteer',
                            style: tt.headlineSmall?.copyWith(
                              fontWeight: FontWeight.bold,
                              color: cs.onSurface,
                            ),
                            textAlign: TextAlign.center,
                          ),
                          const SizedBox(height: 8),

                          // User email
                          Container(
                            padding: const EdgeInsets.symmetric(
                                horizontal: 16, vertical: 8),
                            decoration: BoxDecoration(
                              color: cs.surfaceVariant.withOpacity(0.5),
                              borderRadius: BorderRadius.circular(20),
                            ),
                            child: Row(
                              mainAxisSize: MainAxisSize.min,
                              children: <Widget>[
                                Icon(Icons.email_outlined,
                                    size: 16, color: cs.onSurfaceVariant),
                                const SizedBox(width: 8),
                                Text(
                                  user?.email ?? 'No email',
                                  style: tt.bodyMedium?.copyWith(
                                    color: cs.onSurfaceVariant,
                                    fontWeight: FontWeight.w500,
                                  ),
                                ),
                              ],
                            ),
                          ),
                          const SizedBox(height: 16),

                          // User ID (if available)
                          if (user?.uid != null) ...<Widget>[
                            Container(
                              padding: const EdgeInsets.symmetric(
                                  horizontal: 12, vertical: 6),
                              decoration: BoxDecoration(
                                color: cs.primaryContainer.withOpacity(0.3),
                                borderRadius: BorderRadius.circular(12),
                              ),
                              child: Text(
                                'ID: ${user!.uid.substring(0, 8)}...',
                                style: tt.bodySmall?.copyWith(
                                  color: cs.onPrimaryContainer,
                                  fontFamily: 'monospace',
                                ),
                              ),
                            ),
                          ],
                        ],
                      ),
                    ),
                  ),

                  // ── Phone number card ──────────────────────────────────
                  const SizedBox(height: 16),
                  StreamBuilder<Map<String, dynamic>?>(
                    stream: UserService.instance.profileStream(),
                    builder: (context, snapshot) {
                      final phone = snapshot.data?['phone'] as String?;
                      return Card(
                        elevation: 4,
                        shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(16)),
                        child: ListTile(
                          leading: Container(
                            padding: const EdgeInsets.all(8),
                            decoration: BoxDecoration(
                              color: Colors.red.withOpacity(0.1),
                              borderRadius: BorderRadius.circular(10),
                            ),
                            child: const Icon(Icons.sms_outlined,
                                color: Colors.red),
                          ),
                          title: const Text('Emergency SMS',
                              style: TextStyle(fontWeight: FontWeight.w700)),
                          subtitle: Text(
                            phone != null && phone.isNotEmpty
                                ? phone
                                : 'Tap to add your phone number',
                            style: TextStyle(
                              color: phone != null && phone.isNotEmpty
                                  ? Colors.green.shade700
                                  : Colors.orange.shade700,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                          trailing: IconButton(
                            icon: const Icon(Icons.edit_outlined),
                            onPressed: () => _editPhone(context, phone),
                          ),
                        ),
                      );
                    },
                  ),

                  Card(
                    elevation: 2,
                    shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(16)),
                    child: Column(
                      children: <Widget>[
                        Padding(
                          padding: const EdgeInsets.all(16),
                          child: Row(
                            children: <Widget>[
                              Icon(Icons.settings_rounded, color: cs.primary),
                              const SizedBox(width: 12),
                              Text(
                                'Settings',
                                style: tt.titleLarge?.copyWith(
                                  fontWeight: FontWeight.bold,
                                  color: cs.onSurface,
                                ),
                              ),
                            ],
                          ),
                        ),
                        const Divider(height: 1),
                        FutureBuilder<bool>(
                          future: MockService.I.getNotificationEnabled(),
                          builder:
                              (BuildContext context, AsyncSnapshot<bool> snap) {
                            final bool v = snap.data ?? true;
                            return SwitchListTile(
                              title: const Text('Enable notifications'),
                              subtitle:
                                  const Text('Receive alerts and updates'),
                              value: v,
                              onChanged: (bool nv) => MockService.I
                                  .setNotificationEnabled(nv)
                                  .then((_) =>
                                      (context as Element).markNeedsBuild()),
                              secondary: Icon(
                                  Icons.notifications_active_outlined,
                                  color: cs.primary),
                            );
                          },
                        ),
                        SwitchListTile(
                          title: const Text('Dark mode'),
                          subtitle: const Text(
                              'Switch between light and dark themes'),
                          value: false,
                          onChanged: (_) {},
                          secondary:
                              Icon(Icons.dark_mode_outlined, color: cs.primary),
                        ),
                      ],
                    ),
                  ),

                  const SizedBox(height: 16),

                  // App info section
                  Card(
                    elevation: 2,
                    shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(16)),
                    child: Column(
                      children: <Widget>[
                        Padding(
                          padding: const EdgeInsets.all(16),
                          child: Row(
                            children: <Widget>[
                              Icon(Icons.info_rounded, color: cs.primary),
                              const SizedBox(width: 12),
                              Text(
                                'App Information',
                                style: tt.titleLarge?.copyWith(
                                  fontWeight: FontWeight.bold,
                                  color: cs.onSurface,
                                ),
                              ),
                            ],
                          ),
                        ),
                        const Divider(height: 1),
                        ListTile(
                          leading: Icon(Icons.info_outline,
                              color: cs.onSurfaceVariant),
                          title: const Text('Version'),
                          subtitle: const Text('1.0.0'),
                          trailing: Icon(Icons.chevron_right,
                              color: cs.onSurfaceVariant),
                          onTap: () {},
                        ),
                        ListTile(
                          leading: Icon(Icons.help_outline,
                              color: cs.onSurfaceVariant),
                          title: const Text('Help & Support'),
                          subtitle: const Text('Get help and contact support'),
                          trailing: Icon(Icons.chevron_right,
                              color: cs.onSurfaceVariant),
                          onTap: () {},
                        ),
                      ],
                    ),
                  ),

                  const SizedBox(height: 24),

                  // Sign out button
                  SizedBox(
                    width: double.infinity,
                    child: FilledButton.icon(
                      onPressed: () async {
                        await AuthService.instance.signOut();
                        if (!context.mounted) return;
                        ScaffoldMessenger.of(context).showSnackBar(
                          const SnackBar(
                              content: Text('Signed out successfully')),
                        );
                        Navigator.of(context)
                            .popUntil((Route<dynamic> route) => route.isFirst);
                      },
                      icon: const Icon(Icons.logout_rounded),
                      label: const Text('Sign Out'),
                      style: FilledButton.styleFrom(
                        backgroundColor: cs.error,
                        foregroundColor: cs.onError,
                        padding: const EdgeInsets.symmetric(vertical: 16),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(16),
                        ),
                      ),
                    ),
                  ),

                  const SizedBox(height: 32),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
