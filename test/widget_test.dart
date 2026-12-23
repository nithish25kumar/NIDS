// Tests for alert parsing and the login screen. These need no backend.

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:shieldx/models/alert.dart';
import 'package:provider/provider.dart';
import 'package:shieldx/screens/alerts_screen.dart';
import 'package:shieldx/screens/dashboard_screen.dart';
import 'package:shieldx/screens/login_screen.dart';
import 'package:shieldx/services/ids_state.dart';
import 'package:shieldx/theme.dart';
import 'package:shieldx/widgets/alert_tile.dart';
import 'package:shieldx/widgets/alert_detail_sheet.dart';
import 'package:shieldx/widgets/alert_timeline.dart';
import 'package:shieldx/widgets/ranked_list.dart';
import 'package:shieldx/widgets/sensor_panel.dart';

IdsAlert _alert(DateTime t, {Severity severity = Severity.critical, List<AlertReason> reasons = const []}) =>
    IdsAlert(
      timestamp: t,
      sourceIp: '10.0.0.5',
      destinationIp: '10.0.0.9',
      detectionType: 'anomaly',
      ruleOrLabel: 'DDoS',
      severity: severity,
      reasons: reasons,
    );

Widget _app(Widget child) =>
    MaterialApp(theme: buildTheme(Brightness.dark), home: Scaffold(body: child));

void main() {
  // Real fonts: the default test font is far wider and overflows falsely.
  setUpAll(() async {
    TestWidgetsFlutterBinding.ensureInitialized();
    await (FontLoader(kSansFont)
          ..addFont(rootBundle.load('assets/fonts/IBMPlexSans-Regular.ttf'))
          ..addFont(rootBundle.load('assets/fonts/IBMPlexSans-SemiBold.ttf')))
        .load();
    await (FontLoader(kMonoFont)..addFont(rootBundle.load('assets/fonts/IBMPlexMono-Regular.ttf'))).load();
  });

  group('IdsAlert.fromJson', () {
    test('parses a full ML alert with reasons', () {
      final alert = IdsAlert.fromJson({
        'id': 7,
        'timestamp': '2026-01-01T10:00:00Z',
        'source_ip': '10.0.0.5',
        'destination_ip': '10.0.0.9',
        'destination_port': 80,
        'protocol': 'TCP',
        'detection_type': 'anomaly',
        'rule_or_label': 'PortScan',
        'severity': 'warning',
        'confidence': 0.97,
        'description': 'classified as PortScan',
        'reasons': [
          {
            'feature': 'Flow Packets/s',
            'label': 'Packet rate',
            'unit': 'packets/s',
            'value': 2000.0,
            'typical_benign': 25.0,
            'contribution': 0.42,
          }
        ],
      });

      expect(alert.severity, Severity.warning);
      expect(alert.ruleOrLabel, 'PortScan');
      expect(alert.reasons, hasLength(1));
      expect(alert.reasons.first.label, 'Packet rate');
      expect(alert.reasons.first.format(2000), '2000 packets/s');
    });

    test('tolerates a signature alert with no reasons or ports', () {
      final alert = IdsAlert.fromJson({
        'timestamp': 'not-a-date',
        'rule_or_label': 'Port Scan',
        'severity': 'critical',
        'detection_type': 'signature',
      });

      expect(alert.severity, Severity.critical);
      expect(alert.reasons, isEmpty);
      expect(alert.sourcePort, isNull);
    });
  });

  testWidgets('login screen shows username and password fields', (tester) async {
    await tester.pumpWidget(const MaterialApp(home: LoginScreen()));
    expect(find.byType(TextField), findsNWidgets(2));
  });

  group('bucketAlerts', () {
    final t = DateTime(2026, 1, 1, 10);

    test('keeps every alert, including the oldest and newest', () {
      final buckets = bucketAlerts([
        for (var i = 0; i <= 48; i++) _alert(t.add(Duration(minutes: i))),
      ]);
      expect(buckets, hasLength(24));
      expect(buckets.map((b) => b.total).reduce((a, b) => a + b), 49);
      expect(buckets.first.total, greaterThan(0));
      expect(buckets.last.total, greaterThan(0));
    });

    test('handles no alerts and alerts at one instant', () {
      expect(bucketAlerts([]), isEmpty);
      expect(bucketAlerts([_alert(t), _alert(t)]).last.total, 2);
    });
  });

  test('rankByCount sorts by count and applies the limit', () {
    final ranked = rankByCount(['a', 'b', 'b', 'c', 'c', 'c'], limit: 2);
    expect(ranked.map((e) => '${e.key}${e.value}'), ['c3', 'b2']);
  });

  testWidgets('tapping an alert opens its detail with the reasons', (tester) async {
    final alert = _alert(DateTime(2026, 1, 1), reasons: [
      AlertReason(label: 'Packet rate', unit: 'packets/s', value: 2000, typicalBenign: 25, contribution: 0.42),
    ]);
    await tester.pumpWidget(_app(Builder(
      builder: (context) => AlertTile(alert: alert, onTap: () => showAlertDetail(context, alert)),
    )));
    await tester.tap(find.byType(AlertTile));
    await tester.pumpAndSettle();

    expect(find.text('Why This Fired'), findsOneWidget);
    expect(find.text('Packet rate'), findsOneWidget);
    expect(find.text('42%'), findsOneWidget);
  });

  testWidgets('sensor panel never claims to be watching when it is not', (tester) async {
    final state = IdsState();
    Future<void> show() => tester.pumpWidget(_app(SensorPanel(key: UniqueKey(), state: state)));

    await show();
    expect(find.text('Connecting'), findsOneWidget);

    state.stats = {'monitoring_active': false, 'monitoring_error': 'needs root'};
    await show();
    expect(find.text('needs root'), findsOneWidget);

    state.monitoringActive = true;
    await show();
    expect(find.text('Watching live traffic'), findsOneWidget);

    state.error = 'Connection refused';
    await show();
    expect(find.text('Watching live traffic'), findsNothing);
    expect(find.text('Can\'t load live data'), findsOneWidget);
  });

  testWidgets('screens fit a small phone with large text', (tester) async {
    tester.view.physicalSize = const Size(320, 640);
    tester.view.devicePixelRatio = 1;
    tester.platformDispatcher.textScaleFactorTestValue = 1.4;
    addTearDown(tester.view.reset);
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);

    final state = IdsState()
      ..stats = {'total_alerts': 1234567, 'critical': 1000000, 'warning': 234567}
      ..alerts = [
        for (final s in Severity.values) _alert(DateTime(2026, 1, 1, 10, s.index), severity: s),
      ];
    for (final screen in const [DashboardScreen(), AlertsScreen()]) {
      await tester.pumpWidget(ChangeNotifierProvider.value(value: state, child: _app(screen)));
      await tester.drag(find.byType(Scrollable).last, const Offset(0, -600));
      await tester.pump();
      expect(tester.takeException(), isNull);
    }
  });

  testWidgets('severity filter and search narrow the alert list', (tester) async {
    final state = IdsState()
      ..alerts = [
        _alert(DateTime(2026, 1, 1)),
        _alert(DateTime(2026, 1, 1), severity: Severity.warning),
      ];
    await tester.pumpWidget(ChangeNotifierProvider.value(value: state, child: _app(const AlertsScreen())));
    expect(find.byType(AlertTile), findsNWidgets(2));

    await tester.tap(find.widgetWithText(FilterChip, 'Critical  1'));
    await tester.pump();
    expect(find.byType(AlertTile), findsOneWidget);

    await tester.enterText(find.byType(TextField), 'nothing like this');
    await tester.pump();
    await tester.tap(find.text('Show all alerts'));
    await tester.pump();
    expect(find.byType(AlertTile), findsNWidgets(2));
  });
}
