import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../models/alert.dart';
import '../theme.dart';

/// Time for alerts from today, date and time for older ones.
String alertTime(DateTime timestamp, {DateTime? now}) {
  final t = timestamp.toLocal();
  final n = (now ?? DateTime.now()).toLocal();
  final today = t.year == n.year && t.month == n.month && t.day == n.day;
  return DateFormat(today ? 'HH:mm:ss' : 'd MMM HH:mm').format(t);
}

class AlertTile extends StatelessWidget {
  final IdsAlert alert;
  final VoidCallback? onTap;

  const AlertTile({super.key, required this.alert, this.onTap});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final color = severityColor(context, alert.severity);
    final port = alert.destinationPort != null ? ':${alert.destinationPort}' : '';

    return InkWell(
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        child: Row(
          children: [
            Icon(
              severityIcon(alert.severity),
              color: color,
              size: 22,
              semanticLabel: severityLabel(alert.severity),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    alert.ruleOrLabel,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: theme.textTheme.titleSmall,
                  ),
                  const SizedBox(height: 3),
                  Text(
                    '${alert.sourceIp} → ${alert.destinationIp}$port',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: theme.textTheme.bodySmall?.merge(kMono),
                  ),
                ],
              ),
            ),
            const SizedBox(width: 12),
            Column(
              crossAxisAlignment: CrossAxisAlignment.end,
              children: [
                Text(alertTime(alert.timestamp), style: theme.textTheme.bodySmall?.merge(kMono)),
                const SizedBox(height: 3),
                Text(
                  alert.confidence != null
                      ? '${(alert.confidence! * 100).toStringAsFixed(0)}% sure'
                      : 'Rule match',
                  style: theme.textTheme.bodySmall,
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
