import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/alert.dart';
import '../services/ids_state.dart';
import '../theme.dart';
import '../widgets/alert_detail_sheet.dart';
import '../widgets/alert_tile.dart';
import '../widgets/alert_timeline.dart';
import '../widgets/panel.dart';
import '../widgets/ranked_list.dart';
import '../widgets/sensor_panel.dart';
import '../widgets/stat_card.dart';

class DashboardScreen extends StatelessWidget {
  final VoidCallback? onSeeAllAlerts;
  const DashboardScreen({super.key, this.onSeeAllAlerts});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<IdsState>();
    final alerts = state.alerts;
    final connected = state.stats.isNotEmpty;

    return RefreshIndicator(
      onRefresh: state.refreshAll,
      child: LayoutBuilder(
        builder: (context, constraints) {
          final wide = constraints.maxWidth >= 720;
          return ListView(
            physics: const AlwaysScrollableScrollPhysics(),
            padding: const EdgeInsets.fromLTRB(16, 8, 16, 32),
            children: [
              SensorPanel(state: state),
              if (connected) ...[
                const SizedBox(height: 12),
                _Totals(stats: state.stats),
              ],
              if (alerts.isNotEmpty) ...[
                const SizedBox(height: 12),
                Panel(
                  title: 'Alerts over time',
                  caption: 'Latest ${alerts.length}',
                  child: AlertTimeline(alerts: alerts),
                ),
                const SizedBox(height: 12),
                _Pair(
                  wide: wide,
                  first: Panel(
                    title: 'Attack types',
                    caption: 'Latest ${alerts.length}',
                    padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
                    child: RankedList(entries: rankByCount(alerts.map((a) => a.ruleOrLabel))),
                  ),
                  second: Panel(
                    title: 'Top sources',
                    caption: 'Latest ${alerts.length}',
                    padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
                    child: RankedList(entries: rankByCount(alerts.map((a) => a.sourceIp)), mono: true),
                  ),
                ),
              ],
              if (connected) ...[
                const SizedBox(height: 12),
                _RecentAlerts(alerts: alerts.take(6).toList(), onSeeAll: onSeeAllAlerts),
              ],
            ],
          );
        },
      ),
    );
  }
}

class _Totals extends StatelessWidget {
  final Map<String, dynamic> stats;
  const _Totals({required this.stats});

  @override
  Widget build(BuildContext context) {
    final total = (stats['total_alerts'] ?? 0) as int;
    final critical = (stats['critical'] ?? 0) as int;
    final warning = (stats['warning'] ?? 0) as int;

    return Row(
      children: [
        Expanded(
          child: StatCard(
            label: 'All alerts',
            value: total,
            icon: Icons.notifications_rounded,
            iconColor: Theme.of(context).colorScheme.onSurfaceVariant,
          ),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: StatCard(
            label: 'Critical',
            value: critical,
            icon: severityIcon(Severity.critical),
            iconColor: severityColor(context, Severity.critical),
          ),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: StatCard(
            label: 'Warning',
            value: warning,
            icon: severityIcon(Severity.warning),
            iconColor: severityColor(context, Severity.warning),
          ),
        ),
      ],
    );
  }
}

/// Two panels side by side when there is room, stacked when there is not.
class _Pair extends StatelessWidget {
  final bool wide;
  final Widget first;
  final Widget second;
  const _Pair({required this.wide, required this.first, required this.second});

  @override
  Widget build(BuildContext context) {
    if (!wide) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [first, const SizedBox(height: 12), second],
      );
    }
    return IntrinsicHeight(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Expanded(child: first),
          const SizedBox(width: 12),
          Expanded(child: second),
        ],
      ),
    );
  }
}

class _RecentAlerts extends StatelessWidget {
  final List<IdsAlert> alerts;
  final VoidCallback? onSeeAll;
  const _RecentAlerts({required this.alerts, this.onSeeAll});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    if (alerts.isEmpty) {
      return Panel(
        title: 'Recent alerts',
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 12),
          child: Text(
            'No alerts recorded yet. Detected threats will be listed here.',
            style: theme.textTheme.bodyMedium?.copyWith(color: theme.colorScheme.onSurfaceVariant),
          ),
        ),
      );
    }
    return Panel(
      title: 'Recent alerts',
      padding: const EdgeInsets.only(top: 6),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          for (final a in alerts) ...[
            AlertTile(alert: a, onTap: () => showAlertDetail(context, a)),
            const Divider(),
          ],
          TextButton(
            onPressed: onSeeAll,
            style: TextButton.styleFrom(
              minimumSize: const Size.fromHeight(48),
              shape: const RoundedRectangleBorder(),
            ),
            child: const Text('See all alerts'),
          ),
        ],
      ),
    );
  }
}
