import 'dart:math' as math;

import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../models/alert.dart';
import '../theme.dart';

class TimelineBucket {
  final DateTime start;
  final DateTime end;
  final Map<Severity, int> counts = {for (final s in Severity.values) s: 0};

  TimelineBucket(this.start, this.end);

  int get total => counts.values.fold(0, (a, b) => a + b);
}

/// Splits the span between the oldest and newest alert into equal buckets.
List<TimelineBucket> bucketAlerts(List<IdsAlert> alerts, {int buckets = 24}) {
  if (alerts.isEmpty) return const [];
  final times = alerts.map((a) => a.timestamp.toLocal().millisecondsSinceEpoch);
  final end = times.reduce(math.max);
  // A burst still gets a readable axis: never zoom in past one second a bar.
  final start = math.min(times.reduce(math.min), end - buckets * 1000);
  final width = (end - start) / buckets;

  DateTime at(int i) => DateTime.fromMillisecondsSinceEpoch((start + width * i).round());
  final result = [for (var i = 0; i < buckets; i++) TimelineBucket(at(i), at(i + 1))];
  for (final a in alerts) {
    final offset = a.timestamp.millisecondsSinceEpoch - start;
    final i = (offset / width).floor().clamp(0, buckets - 1);
    result[i].counts[a.severity] = result[i].counts[a.severity]! + 1;
  }
  return result;
}

class AlertTimeline extends StatelessWidget {
  final List<IdsAlert> alerts;
  const AlertTimeline({super.key, required this.alerts});

  // Drawn from the baseline up, so critical alerts share one baseline.
  static const _order = [Severity.critical, Severity.warning, Severity.info];

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;
    final buckets = bucketAlerts(alerts);
    if (buckets.isEmpty) return const SizedBox.shrink();

    final span = buckets.last.end.difference(buckets.first.start);
    final format = DateFormat(
      span.inHours >= 20 ? 'd MMM HH:mm' : (span.inMinutes >= 30 ? 'HH:mm' : 'HH:mm:ss'),
    );
    final peak = buckets.map((b) => b.total).reduce(math.max);
    final step = math.max(1, (peak / 2).ceil());
    final present = _order.where((s) => alerts.any((a) => a.severity == s)).toList();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Wrap(
          spacing: 16,
          runSpacing: 4,
          children: [
            for (final s in present)
              Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Container(
                    width: 10,
                    height: 10,
                    decoration: BoxDecoration(
                      color: severityColor(context, s),
                      borderRadius: BorderRadius.circular(3),
                    ),
                  ),
                  const SizedBox(width: 6),
                  Text(severityLabel(s), style: theme.textTheme.bodySmall),
                ],
              ),
          ],
        ),
        const SizedBox(height: 14),
        SizedBox(
          height: 130,
          child: LayoutBuilder(
            builder: (context, constraints) {
              final barWidth = ((constraints.maxWidth - 32) / buckets.length * 0.68).clamp(3.0, 22.0);
              return BarChart(
                BarChartData(
                  maxY: (step * 2).toDouble(),
                  alignment: BarChartAlignment.spaceBetween,
                  borderData: FlBorderData(show: false),
                  gridData: FlGridData(
                    drawVerticalLine: false,
                    horizontalInterval: step.toDouble(),
                    getDrawingHorizontalLine: (_) =>
                        FlLine(color: scheme.outlineVariant, strokeWidth: 1),
                  ),
                  titlesData: FlTitlesData(
                    topTitles: const AxisTitles(),
                    rightTitles: const AxisTitles(),
                    bottomTitles: const AxisTitles(),
                    leftTitles: AxisTitles(
                      sideTitles: SideTitles(
                        showTitles: true,
                        reservedSize: 28,
                        interval: step.toDouble(),
                        getTitlesWidget: (v, _) => Text(
                          v.toInt().toString(),
                          style: theme.textTheme.bodySmall?.merge(kMono).copyWith(fontSize: 11),
                        ),
                      ),
                    ),
                  ),
                  barTouchData: BarTouchData(
                    touchExtraThreshold: const EdgeInsets.symmetric(horizontal: 4, vertical: 130),
                    touchTooltipData: BarTouchTooltipData(
                      fitInsideHorizontally: true,
                      fitInsideVertically: true,
                      getTooltipColor: (_) => scheme.inverseSurface,
                      getTooltipItem: (group, _, __, ___) {
                        final b = buckets[group.x];
                        if (b.total == 0) return null;
                        final lines = [
                          for (final s in present)
                            if (b.counts[s]! > 0) '${b.counts[s]} ${severityLabel(s).toLowerCase()}',
                        ];
                        return BarTooltipItem(
                          '${format.format(b.start)}\n${lines.join('\n')}',
                          TextStyle(
                            fontFamily: kSansFont,
                            color: scheme.onInverseSurface,
                            fontSize: 12,
                            height: 1.4,
                          ),
                        );
                      },
                    ),
                  ),
                  barGroups: [
                    for (var i = 0; i < buckets.length; i++)
                      BarChartGroupData(x: i, barRods: [_rod(context, buckets[i], barWidth)]),
                  ],
                ),
              );
            },
          ),
        ),
        const SizedBox(height: 6),
        Padding(
          padding: const EdgeInsets.only(left: 28),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(format.format(buckets.first.start), style: theme.textTheme.bodySmall?.merge(kMono)),
              Text(format.format(buckets.last.end), style: theme.textTheme.bodySmall?.merge(kMono)),
            ],
          ),
        ),
      ],
    );
  }

  BarChartRodData _rod(BuildContext context, TimelineBucket bucket, double width) {
    final surface = Theme.of(context).colorScheme.surfaceContainerLow;
    var from = 0.0;
    final items = <BarChartRodStackItem>[];
    for (final s in _order) {
      final n = bucket.counts[s]!;
      if (n == 0) continue;
      items.add(BarChartRodStackItem(
        from,
        from + n,
        severityColor(context, s),
        BorderSide(color: surface, width: 1),
      ));
      from += n;
    }
    return BarChartRodData(
      toY: from,
      width: width,
      color: Colors.transparent,
      borderRadius: const BorderRadius.vertical(top: Radius.circular(3)),
      rodStackItems: items,
    );
  }
}
