// Tests for alert parsing and the login screen. These need no backend.

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:shieldx/models/alert.dart';
import 'package:shieldx/screens/login_screen.dart';

void main() {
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
}
