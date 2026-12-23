import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../services/ids_state.dart';
import '../theme.dart';
import '../widgets/brand_mark.dart';
import 'alerts_screen.dart';
import 'dashboard_screen.dart';
import 'login_screen.dart';

class DashboardShell extends StatefulWidget {
  const DashboardShell({super.key});

  @override
  State<DashboardShell> createState() => _DashboardShellState();
}

class _DashboardShellState extends State<DashboardShell> {
  static const _tabs = [
    (label: 'Dashboard', icon: Icons.space_dashboard_outlined, selected: Icons.space_dashboard_rounded),
    (label: 'Alerts', icon: Icons.notifications_outlined, selected: Icons.notifications_rounded),
  ];

  int _index = 0;

  @override
  void initState() {
    super.initState();
    // After the first frame: refreshAll notifies listeners straight away.
    final state = context.read<IdsState>();
    WidgetsBinding.instance.addPostFrameCallback((_) => state.refreshAll());
  }

  void _select(int i) => setState(() => _index = i);

  Future<void> _logout() async {
    await context.read<IdsState>().api.logout();
    if (!mounted) return;
    Navigator.of(context).pushReplacement(
      MaterialPageRoute(builder: (_) => const LoginScreen()),
    );
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<IdsState>();
    final theme = Theme.of(context);
    final wide = MediaQuery.sizeOf(context).width >= kWideLayout;

    final screens = IndexedStack(
      index: _index,
      children: [
        DashboardScreen(onSeeAllAlerts: () => _select(1)),
        const AlertsScreen(),
      ],
    );

    return Scaffold(
      appBar: AppBar(
        title: Row(
          children: [
            const BrandMark(),
            const SizedBox(width: 10),
            Text(_tabs[_index].label, style: theme.textTheme.titleLarge),
          ],
        ),
        actions: [
          if (state.monitoringActive && state.error == null) const _LiveBadge(),
          IconButton(
            icon: const Icon(Icons.refresh_rounded),
            tooltip: 'Refresh',
            onPressed: state.refreshAll,
          ),
          IconButton(
            icon: const Icon(Icons.logout_rounded),
            tooltip: 'Sign out',
            onPressed: _logout,
          ),
          const SizedBox(width: 4),
        ],
      ),
      body: wide
          ? Row(
              children: [
                NavigationRail(
                  selectedIndex: _index,
                  onDestinationSelected: _select,
                  labelType: NavigationRailLabelType.all,
                  destinations: [
                    for (final t in _tabs)
                      NavigationRailDestination(
                        icon: Icon(t.icon),
                        selectedIcon: Icon(t.selected),
                        label: Text(t.label),
                      ),
                  ],
                ),
                Expanded(
                  child: Align(
                    alignment: Alignment.topCenter,
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 1100),
                      child: screens,
                    ),
                  ),
                ),
              ],
            )
          : screens,
      bottomNavigationBar: wide
          ? null
          : NavigationBar(
              selectedIndex: _index,
              onDestinationSelected: _select,
              destinations: [
                for (final t in _tabs)
                  NavigationDestination(
                    icon: Icon(t.icon),
                    selectedIcon: Icon(t.selected),
                    label: t.label,
                  ),
              ],
            ),
    );
  }
}

class _LiveBadge extends StatelessWidget {
  const _LiveBadge();

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.only(right: 4),
      child: Row(
        children: [
          Icon(Icons.circle, size: 9, color: theme.colorScheme.primary),
          const SizedBox(width: 6),
          Text('Live', style: theme.textTheme.titleSmall),
        ],
      ),
    );
  }
}
