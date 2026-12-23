import 'package:flutter/material.dart';

import '../services/ids_state.dart';
import 'panel.dart';

/// Says whether traffic is being watched right now, and lets you change it.
class SensorPanel extends StatelessWidget {
  final IdsState state;
  const SensorPanel({super.key, required this.state});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;
    final stats = state.stats;
    final active = state.monitoringActive;
    final offline = state.error != null;
    final connecting = !offline && stats.isEmpty;
    final sensorError = active ? null : stats['monitoring_error'] as String?;

    final (IconData icon, Color color, String title, String detail) = switch (null) {
      _ when offline => (
          Icons.cloud_off_rounded,
          scheme.error,
          'Can\'t load live data',
          '${state.error}\nRetrying every few seconds.',
        ),
      _ when connecting => (
          Icons.sync_rounded,
          scheme.onSurfaceVariant,
          'Connecting',
          'Waiting for the ShieldX backend.',
        ),
      _ when sensorError != null => (
          Icons.error_rounded,
          scheme.error,
          'Sensor stopped',
          sensorError,
        ),
      _ when active && stats['monitoring_mode'] == 'replay' => (
          Icons.replay_rounded,
          scheme.primary,
          'Replaying recorded traffic',
          'Alerts come from a saved capture, not your live network.',
        ),
      _ when active => (
          Icons.sensors_rounded,
          scheme.primary,
          'Watching live traffic',
          'New alerts appear here as they are detected.',
        ),
      _ => (
          Icons.sensors_off_rounded,
          scheme.onSurfaceVariant,
          'Sensor is off',
          'Traffic is not being checked. Start the sensor to detect threats.',
        ),
    };

    final status = Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          width: 44,
          height: 44,
          decoration: BoxDecoration(
            color: color.withValues(alpha: 0.14),
            borderRadius: BorderRadius.circular(12),
          ),
          child: Icon(icon, color: color),
        ),
        const SizedBox(width: 14),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(title, style: theme.textTheme.titleLarge),
              const SizedBox(height: 4),
              Text(
                detail,
                style: theme.textTheme.bodyMedium?.copyWith(color: scheme.onSurfaceVariant),
              ),
              if (!offline && !connecting) ...[
                const SizedBox(height: 10),
                _ModelStatus(loaded: stats['ml_model_loaded'] == true),
              ],
            ],
          ),
        ),
      ],
    );

    final button = _SensorButton(state: state, enabled: !offline && !connecting);

    return Panel(
      child: LayoutBuilder(
        builder: (context, constraints) => constraints.maxWidth >= 560
            ? Row(children: [Expanded(child: status), const SizedBox(width: 24), button])
            : Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [status, const SizedBox(height: 16), button],
              ),
      ),
    );
  }
}

class _ModelStatus extends StatelessWidget {
  final bool loaded;
  const _ModelStatus({required this.loaded});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(
          loaded ? Icons.check_circle_rounded : Icons.remove_circle_outline_rounded,
          size: 16,
          color: loaded ? theme.colorScheme.primary : theme.colorScheme.onSurfaceVariant,
        ),
        const SizedBox(width: 6),
        Expanded(
          child: Text(
            loaded ? 'ML model loaded' : 'ML model not loaded, only signature rules apply',
            style: theme.textTheme.bodySmall,
          ),
        ),
      ],
    );
  }
}

class _SensorButton extends StatelessWidget {
  final IdsState state;
  final bool enabled;
  const _SensorButton({required this.state, required this.enabled});

  Future<void> _toggle(BuildContext context) async {
    final messenger = ScaffoldMessenger.of(context);
    final error = await state.toggleMonitoring();
    if (error != null) {
      messenger.showSnackBar(SnackBar(content: Text(error)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final onPressed = enabled && !state.switchingMonitoring ? () => _toggle(context) : null;
    return state.monitoringActive
        ? OutlinedButton.icon(
            onPressed: onPressed,
            icon: const Icon(Icons.stop_rounded),
            label: const Text('Stop sensor'),
          )
        : FilledButton.icon(
            onPressed: onPressed,
            icon: const Icon(Icons.play_arrow_rounded),
            label: const Text('Start sensor'),
          );
  }
}
