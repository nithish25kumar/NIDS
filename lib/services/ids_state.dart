import 'dart:async';
import 'package:flutter/foundation.dart';

import '../models/alert.dart';
import 'api_service.dart';
import 'websocket_service.dart';

/// Drops Dart's "Exception: " prefix so the text can be shown to people.
String readableError(Object e) => e.toString().replaceFirst('Exception: ', '');

class IdsState extends ChangeNotifier {
  final ApiService api = ApiService();
  final WebSocketService _ws = WebSocketService();
  Timer? _pollTimer;

  List<IdsAlert> alerts = [];
  Map<String, dynamic> stats = {};
  bool monitoringActive = false;
  bool loading = false;

  /// True while a start or stop request is on its way to the backend.
  bool switchingMonitoring = false;
  String? error;

  void startListening() {
    _ws.connect();  // async; fire and forget
    _ws.alertStream.listen((alert) {
      alerts.insert(0, alert);
      if (alerts.length > 500) alerts.removeLast(); // cap in-memory list
      notifyListeners();
    });

    // Backup polling: refresh from the REST API every 4 seconds regardless
    // of whether the WebSocket push is working. This guarantees the UI
    // stays up to date even if a live push is dropped or delayed.
    _pollTimer?.cancel();
    _pollTimer = Timer.periodic(const Duration(seconds: 4), (_) {
      refreshAll();
    });
  }

  Future<void> refreshAll() async {
    loading = true;
    notifyListeners();
    try {
      final fetched = await api.fetchAlerts(limit: 100);
      final fetchedStats = await api.fetchStats();
      alerts = fetched;
      stats = fetchedStats;
      monitoringActive = fetchedStats['monitoring_active'] == true;
      error = null;
    } catch (e) {
      error = readableError(e);
    } finally {
      loading = false;
      notifyListeners();
    }
  }

  /// Starts or stops the sensor. Returns an error message, or null on success.
  Future<String?> toggleMonitoring({String mode = 'live', String? csvPath}) async {
    switchingMonitoring = true;
    notifyListeners();
    try {
      if (monitoringActive) {
        await api.stopMonitoring();
      } else {
        await api.startMonitoring(mode: mode, csvPath: csvPath);
      }
      monitoringActive = !monitoringActive;
      return null;
    } catch (e) {
      return readableError(e);
    } finally {
      switchingMonitoring = false;
      notifyListeners();
    }
  }

  @override
  void dispose() {
    _pollTimer?.cancel();
    _ws.dispose();
    super.dispose();
  }
}
