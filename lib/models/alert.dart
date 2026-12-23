enum Severity { info, warning, critical }

Severity severityFromString(String s) {
  switch (s.toLowerCase()) {
    case 'critical':
      return Severity.critical;
    case 'warning':
      return Severity.warning;
    default:
      return Severity.info;
  }
}

class IdsAlert {
  final int? id;
  final DateTime timestamp;
  final String sourceIp;
  final String destinationIp;
  final int? sourcePort;
  final int? destinationPort;
  final String? protocol;
  final String detectionType; // "signature" | "anomaly"
  final String ruleOrLabel;
  final Severity severity;
  final double? confidence;
  final String? description;
  final List<AlertReason> reasons;

  IdsAlert({
    this.id,
    required this.timestamp,
    required this.sourceIp,
    required this.destinationIp,
    this.sourcePort,
    this.destinationPort,
    this.protocol,
    required this.detectionType,
    required this.ruleOrLabel,
    required this.severity,
    this.confidence,
    this.description,
    this.reasons = const [],
  });

  factory IdsAlert.fromJson(Map<String, dynamic> json) {
    return IdsAlert(
      id: json['id'] is int ? json['id'] as int : null,
      timestamp: DateTime.tryParse(json['timestamp']?.toString() ?? '') ?? DateTime.now(),
      sourceIp: json['source_ip']?.toString() ?? 'unknown',
      destinationIp: json['destination_ip']?.toString() ?? 'unknown',
      sourcePort: json['source_port'] is int ? json['source_port'] as int : null,
      destinationPort: json['destination_port'] is int ? json['destination_port'] as int : null,
      protocol: json['protocol']?.toString(),
      detectionType: json['detection_type']?.toString() ?? 'unknown',
      ruleOrLabel: json['rule_or_label']?.toString() ?? 'Unknown',
      severity: severityFromString(json['severity']?.toString() ?? 'info'),
      confidence: (json['confidence'] is num) ? (json['confidence'] as num).toDouble() : null,
      description: json['description']?.toString(),
      reasons: (json['reasons'] as List?)
              ?.map((e) => AlertReason.fromJson(e as Map<String, dynamic>))
              .toList() ??
          const [],
    );
  }
}


/// One "why did this fire?" line from the backend's explainer.
class AlertReason {
  final String label;
  final String unit;
  final double value;
  final double typicalBenign;
  final double contribution;

  AlertReason({
    required this.label,
    required this.unit,
    required this.value,
    required this.typicalBenign,
    required this.contribution,
  });

  factory AlertReason.fromJson(Map<String, dynamic> json) {
    double num_(dynamic v) => (v is num) ? v.toDouble() : 0.0;
    return AlertReason(
      label: json['label']?.toString() ?? json['feature']?.toString() ?? 'Feature',
      unit: json['unit']?.toString() ?? '',
      value: num_(json['value']),
      typicalBenign: num_(json['typical_benign']),
      contribution: num_(json['contribution']),
    );
  }

  String format(double v) {
    final rounded = v.abs() >= 1000 ? v.toStringAsFixed(0) : v.toStringAsFixed(2);
    return unit.isEmpty ? rounded : '$rounded $unit';
  }
}
