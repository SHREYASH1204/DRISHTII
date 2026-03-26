import 'package:flutter/material.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'screens/homescreen.dart';
import 'screens/login_screen.dart';
import 'screens/emergency_banner.dart';
import 'services/proximity_alert_service.dart';
import 'firebase_options.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Volunteer Connect',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(
          seedColor: Colors.teal,
          brightness: Brightness.light,
        ),
        useMaterial3: true,
        appBarTheme: const AppBarTheme(centerTitle: true),
        inputDecorationTheme: const InputDecorationTheme(
          border: OutlineInputBorder(),
        ),
      ),
      home: const FirebaseInitGate(),
    );
  }
}

// ---------------------------------------------------------------------------

class FirebaseInitGate extends StatefulWidget {
  const FirebaseInitGate({super.key});

  @override
  State<FirebaseInitGate> createState() => _FirebaseInitGateState();
}

class _FirebaseInitGateState extends State<FirebaseInitGate> {
  late final Future<bool> _initFuture = _initializeFirebaseSafe();

  Future<bool> _initializeFirebaseSafe() async {
    try {
      await Firebase.initializeApp(
        options: DefaultFirebaseOptions.currentPlatform,
      );
      // Start listening for proximity alerts immediately after Firebase is up
      await ProximityAlertService.instance.start();
      return true;
    } catch (e) {
      debugPrint('Firebase initialization error: $e');
      return false;
    }
  }

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<bool>(
      future: _initFuture,
      builder: (BuildContext context, AsyncSnapshot<bool> snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Scaffold(
              body: Center(child: CircularProgressIndicator()));
        }
        final bool initialized = snapshot.data == true;
        if (!initialized) {
          return const _FirebaseSetupInstructions();
        }
        // Wrap AuthGate with EmergencyBannerWrapper so the banner can
        // overlay ANY screen in the entire app.
        return const EmergencyBannerWrapper(child: AuthGate());
      },
    );
  }
}

class _FirebaseSetupInstructions extends StatelessWidget {
  const _FirebaseSetupInstructions();

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Firebase setup required')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: const <Widget>[
          Text(
            'Firebase is not initialized. On desktop/web, you must generate firebase_options.dart.',
            style: TextStyle(fontWeight: FontWeight.w600),
          ),
          SizedBox(height: 12),
          Text('Steps:'),
          SizedBox(height: 8),
          Text('1. Install FlutterFire CLI: dart pub global activate flutterfire_cli'),
          Text('2. Run: flutterfire configure'),
          Text('3. Import generated firebase_options.dart and initialize with options:'),
          SizedBox(height: 8),
          Text(
              "import 'firebase_options.dart';\nawait Firebase.initializeApp(options: DefaultFirebaseOptions.currentPlatform);")
        ],
      ),
    );
  }
}

class AuthGate extends StatelessWidget {
  const AuthGate({super.key});

  @override
  Widget build(BuildContext context) {
    return StreamBuilder<User?>(
      stream: FirebaseAuth.instance.authStateChanges(),
      builder: (BuildContext context, AsyncSnapshot<User?> snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Scaffold(
            body: Center(child: CircularProgressIndicator()),
          );
        }
        if (snapshot.hasData) {
          return const HomeScreen();
        }
        return const LoginScreen();
      },
    );
  }
}
