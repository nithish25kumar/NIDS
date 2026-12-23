import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:intl/intl.dart';

import '../models/alert.dart';
import '../theme.dart';

Future<void> showAlertDetail(BuildContext context, IdsAlert alert) {
  return showModalBottomSheet(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    showDragHandle: true,
    constraints: const BoxConstraints(maxWidth: 640),
    backgroundColor: Theme.of(context).colorScheme.surfaceContainerLow,
    builder: (_) => DraggableScrollableSheet(
      initialChildSize: 0.75,
      minChildSize: 0.4,
      maxChildSize: 1,
      expand: false,
      builder: (_, controller) => _AlertDetail(alert: alert, controller: controller),
    ),
  );
}

class _AlertDetail extends StatefulWidget {
  final IdsAlert alert;
  final ScrollController controller;
  const _AlertDetail({required this.alert, required this.controller});

  @override
  State<_AlertDetail> createState() => _AlertDetailState();
}

class _AlertDetailState extends State<_AlertDetail> {
  bool _copied = false;

  Future<void> _copy() async {
    final a = widget.alert;
    await Clipboard.setData(ClipboardData(
      text: '${a.ruleOrLabel}\n'
          '${a.sourceIp}:${a.sourcePort ?? ''} -> ${a.destinationIp}:${a.destinationPort ?? ''}\n'
          'Proto: ${a.protocol ?? '-'}\nTime: ${a.timestamp}',
    ));
    if (mounted) setState(() => _copied = true);
  }

  @override
  Widget build(BuildContext context) {
    final alert = widget.alert;
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;
    final color = severityColor(context, alert.severity);
    final engine = switch (alert.detectionType) {
      'anomaly' => 'ML model',
      'signature' => 'Signature rule',
      final other => other,
    };

    return ListView(
      controller: widget.controller,
      padding: const EdgeInsets.fromLTRB(20, 0, 20, 32),
      children: [
        Row(
          children: [
            Icon(severityIcon(alert.severity), color: color, size: 20),
            const SizedBox(width: 6),
            Text(severityLabel(alert.severity), style: theme.textTheme.titleSmall),
            const Spacer(),
            TextButton.icon(
              onPressed: _copy,
              icon: Icon(_copied ? Icons.check_rounded : Icons.copy_rounded, size: 18),
              label: Text(_copied ? 'Copied' : 'Copy'),
            ),
          ],
        ),
        Text(alert.ruleOrLabel, style: theme.textTheme.headlineSmall),
        if (alert.description != null) ...[
          const SizedBox(height: 6),
          Text(
            alert.description!,
            style: theme.textTheme.bodyMedium?.copyWith(color: scheme.onSurfaceVariant, height: 1.4),
          ),
        ],
        const SizedBox(height: 20),
        _FlowRoute(alert: alert),
        if (alert.reasons.isNotEmpty) ...[
          const SizedBox(height: 28),
          Text('Why This Fired', style: theme.textTheme.titleMedium),
          const SizedBox(height: 4),
          Text(
            'Signals that most pushed the model towards this classification.',
            style: theme.textTheme.bodySmall,
          ),
          const SizedBox(height: 16),
          for (final r in alert.reasons) _ReasonBar(reason: r),
        ],
        const SizedBox(height: 16),
        Text('Details', style: theme.textTheme.titleMedium),
        const SizedBox(height: 8),
        _DetailRow('Detected by', engine),
        if (alert.confidence != null)
          _DetailRow('Confidence', '${(alert.confidence! * 100).toStringAsFixed(1)}%', mono: true),
        _DetailRow('Protocol', alert.protocol ?? 'Not recorded'),
        _DetailRow(
          'Time',
          DateFormat('d MMM yyyy, HH:mm:ss').format(alert.timestamp.toLocal()),
          mono: true,
        ),
      ],
    );
  }
}

class _FlowRoute extends StatelessWidget {
  final IdsAlert alert;
  const _FlowRoute({required this.alert});

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: scheme.surface,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: scheme.outlineVariant),
      ),
      child: Row(
        children: [
          Expanded(child: _Endpoint('From', alert.sourceIp, alert.sourcePort)),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 10),
            child: Icon(Icons.arrow_forward_rounded, color: scheme.onSurfaceVariant, size: 20),
          ),
          Expanded(child: _Endpoint('To', alert.destinationIp, alert.destinationPort)),
        ],
      ),
    );
  }
}

class _Endpoint extends StatelessWidget {
  final String label;
  final String ip;
  final int? port;
  const _Endpoint(this.label, this.ip, this.port);

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: text.bodySmall),
        const SizedBox(height: 2),
        Text(ip, style: text.bodyMedium?.merge(kMono).copyWith(fontWeight: FontWeight.w500)),
        const SizedBox(height: 2),
        Text(port != null ? 'Port $port' : 'No single port', style: text.bodySmall),
      ],
    );
  }
}

class _DetailRow extends StatelessWidget {
  final String label;
  final String value;
  final bool mono;
  const _DetailRow(this.label, this.value, {this.mono = false});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 7),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 116,
            child: Text(
              label,
              style: theme.textTheme.bodyMedium?.copyWith(color: theme.colorScheme.onSurfaceVariant),
            ),
          ),
          Expanded(
            child: Text(
              value,
              style: mono ? theme.textTheme.bodyMedium?.merge(kMono) : theme.textTheme.bodyMedium,
            ),
          ),
        ],
      ),
    );
  }
}

class _ReasonBar extends StatelessWidget {
  final AlertReason reason;
  const _ReasonBar({required this.reason});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;

    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(child: Text(reason.label, style: theme.textTheme.titleSmall)),
              Text(
                '${(reason.contribution * 100).toStringAsFixed(0)}%',
                style: theme.textTheme.bodyMedium?.merge(kMono),
              ),
            ],
          ),
          const SizedBox(height: 6),
          ClipRRect(
            borderRadius: BorderRadius.circular(3),
            child: LinearProgressIndicator(
              value: reason.contribution.clamp(0.0, 1.0),
              minHeight: 6,
              color: scheme.primary,
              backgroundColor: scheme.surfaceContainerHighest,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            'This flow: ${reason.format(reason.value)}\n'
            'Typical safe traffic: ${reason.format(reason.typicalBenign)}',
            style: theme.textTheme.bodySmall?.copyWith(height: 1.45),
          ),
        ],
      ),
    );
  }
}
