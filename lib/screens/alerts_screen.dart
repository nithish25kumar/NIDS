import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/alert.dart';
import '../services/ids_state.dart';
import '../theme.dart';
import '../widgets/alert_detail_sheet.dart';
import '../widgets/alert_tile.dart';

class AlertsScreen extends StatefulWidget {
  const AlertsScreen({super.key});

  @override
  State<AlertsScreen> createState() => _AlertsScreenState();
}

class _AlertsScreenState extends State<AlertsScreen> {
  Severity? _filter;
  final TextEditingController _searchController = TextEditingController();
  String _searchQuery = '';

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  void _clearSearch() {
    _searchController.clear();
    setState(() => _searchQuery = '');
  }

  void _clearAll() {
    _filter = null;
    _clearSearch();
  }

  bool _matches(IdsAlert a) {
    if (_filter != null && a.severity != _filter) return false;
    final q = _searchQuery.toLowerCase();
    return q.isEmpty ||
        a.ruleOrLabel.toLowerCase().contains(q) ||
        a.sourceIp.toLowerCase().contains(q) ||
        a.destinationIp.toLowerCase().contains(q) ||
        (a.protocol?.toLowerCase().contains(q) ?? false);
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final state = context.watch<IdsState>();
    final alerts = state.alerts;
    final shown = alerts.where(_matches).toList();
    int count(Severity s) => alerts.where((a) => a.severity == s).length;

    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 0),
          child: TextField(
            controller: _searchController,
            onChanged: (v) => setState(() => _searchQuery = v.trim()),
            decoration: InputDecoration(
              hintText: 'Search IP, attack or protocol',
              prefixIcon: const Icon(Icons.search_rounded),
              suffixIcon: _searchQuery.isEmpty
                  ? null
                  : IconButton(
                      icon: const Icon(Icons.close_rounded),
                      tooltip: 'Clear search',
                      onPressed: _clearSearch,
                    ),
              contentPadding: EdgeInsets.zero,
            ),
          ),
        ),
        SizedBox(
          height: 60,
          child: ListView(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.symmetric(horizontal: 16),
            children: [
              _FilterChip(
                label: 'All',
                count: alerts.length,
                selected: _filter == null,
                onTap: () => setState(() => _filter = null),
              ),
              for (final s in Severity.values.reversed)
                _FilterChip(
                  label: severityLabel(s),
                  count: count(s),
                  icon: Icon(severityIcon(s), size: 16, color: severityColor(context, s)),
                  selected: _filter == s,
                  onTap: () => setState(() => _filter = s),
                ),
            ],
          ),
        ),
        const Divider(),
        Expanded(
          child: RefreshIndicator(
            onRefresh: state.refreshAll,
            child: shown.isEmpty
                ? _Empty(
                    error: alerts.isEmpty ? state.error : null,
                    filtered: alerts.isNotEmpty,
                    onClear: _clearAll,
                  )
                : ColoredBox(
                    color: scheme.surfaceContainerLow,
                    child: Material(
                      type: MaterialType.transparency,
                      child: ListView.separated(
                        physics: const AlwaysScrollableScrollPhysics(),
                        itemCount: shown.length,
                        separatorBuilder: (_, __) => const Divider(),
                        itemBuilder: (context, i) => AlertTile(
                          alert: shown[i],
                          onTap: () => showAlertDetail(context, shown[i]),
                        ),
                      ),
                    ),
                  ),
          ),
        ),
      ],
    );
  }
}

class _Empty extends StatelessWidget {
  final String? error;
  final bool filtered;
  final VoidCallback onClear;
  const _Empty({required this.error, required this.filtered, required this.onClear});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final (title, detail) = error != null
        ? ('Can\'t load alerts', error!)
        : filtered
            ? ('No matching alerts', 'Nothing in the latest alerts matches this search and filter.')
            : ('No alerts yet', 'Detected threats will be listed here while the sensor is on.');

    // A scroll view, so pull to refresh still works when there is nothing to show.
    return ListView(
      physics: const AlwaysScrollableScrollPhysics(),
      padding: const EdgeInsets.fromLTRB(32, 72, 32, 32),
      children: [
        Text(title, textAlign: TextAlign.center, style: theme.textTheme.titleMedium),
        const SizedBox(height: 6),
        Text(
          detail,
          textAlign: TextAlign.center,
          style: theme.textTheme.bodyMedium?.copyWith(color: theme.colorScheme.onSurfaceVariant),
        ),
        if (filtered) ...[
          const SizedBox(height: 16),
          Center(child: OutlinedButton(onPressed: onClear, child: const Text('Show all alerts'))),
        ],
      ],
    );
  }
}

class _FilterChip extends StatelessWidget {
  final String label;
  final int count;
  final bool selected;
  final Widget? icon;
  final VoidCallback onTap;

  const _FilterChip({
    required this.label,
    required this.count,
    required this.selected,
    required this.onTap,
    this.icon,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;

    return Padding(
      padding: const EdgeInsets.only(right: 8),
      child: Center(
        child: FilterChip(
          showCheckmark: false,
          avatar: icon,
          label: Text.rich(TextSpan(
            text: '$label  ',
            children: [
              TextSpan(text: '$count', style: kMono.copyWith(color: scheme.onSurfaceVariant)),
            ],
          )),
          selected: selected,
          onSelected: (_) => onTap(),
          backgroundColor: scheme.surfaceContainerLow,
          selectedColor: scheme.primary.withValues(alpha: 0.16),
          side: BorderSide(color: selected ? scheme.primary : scheme.outlineVariant),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
        ),
      ),
    );
  }
}
