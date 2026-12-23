import 'package:flutter/material.dart';

import 'models/alert.dart';

const kSansFont = 'IBM Plex Sans';
const kMonoFont = 'IBM Plex Mono';

/// Width from which screens use a side rail and two-column layouts.
const kWideLayout = 840.0;

/// Addresses, ports and measurements are set in mono so digits line up.
const kMono = TextStyle(fontFamily: kMonoFont, letterSpacing: 0);

/// Severity colours, stepped separately for light and dark surfaces and
/// checked for colour-blind separation. Always pair them with an icon or label.
Color severityColor(BuildContext context, Severity s) {
  final dark = Theme.of(context).brightness == Brightness.dark;
  return switch (s) {
    Severity.critical => dark ? const Color(0xFFE8456B) : const Color(0xFFB81D44),
    Severity.warning => dark ? const Color(0xFFC99200) : const Color(0xFFC98200),
    Severity.info => dark ? const Color(0xFF5B8DEF) : const Color(0xFF3B6FD4),
  };
}

IconData severityIcon(Severity s) => switch (s) {
      Severity.critical => Icons.gpp_bad_rounded,
      Severity.warning => Icons.warning_rounded,
      Severity.info => Icons.info_rounded,
    };

String severityLabel(Severity s) => switch (s) {
      Severity.critical => 'Critical',
      Severity.warning => 'Warning',
      Severity.info => 'Info',
    };

ThemeData buildTheme(Brightness brightness) {
  final dark = brightness == Brightness.dark;

  final scheme = ColorScheme.fromSeed(
    seedColor: const Color(0xFF0B6E69),
    brightness: brightness,
  ).copyWith(
    primary: dark ? const Color(0xFF5CC8BE) : const Color(0xFF0B6E69),
    onPrimary: dark ? const Color(0xFF05201E) : Colors.white,
    surface: dark ? const Color(0xFF0D1319) : const Color(0xFFF2F5F6),
    surfaceContainerLow: dark ? const Color(0xFF151C24) : Colors.white,
    surfaceContainer: dark ? const Color(0xFF151C24) : Colors.white,
    surfaceContainerHighest: dark ? const Color(0xFF222C37) : const Color(0xFFE4EAEC),
    onSurface: dark ? const Color(0xFFE8EEF1) : const Color(0xFF14212B),
    onSurfaceVariant: dark ? const Color(0xFF9FAEBA) : const Color(0xFF51626F),
    outlineVariant: dark ? const Color(0xFF283440) : const Color(0xFFD9E1E4),
    error: dark ? const Color(0xFFE8456B) : const Color(0xFFB81D44),
  );

  final base = ThemeData(
    colorScheme: scheme,
    brightness: brightness,
    useMaterial3: true,
    fontFamily: kSansFont,
  );
  final text = base.textTheme;

  return base.copyWith(
    scaffoldBackgroundColor: scheme.surface,
    textTheme: text.copyWith(
      headlineMedium: text.headlineMedium?.copyWith(fontWeight: FontWeight.w600, letterSpacing: -0.5),
      headlineSmall: text.headlineSmall?.copyWith(fontWeight: FontWeight.w600, letterSpacing: -0.3),
      titleLarge: text.titleLarge?.copyWith(fontWeight: FontWeight.w600, letterSpacing: -0.2),
      titleMedium: text.titleMedium?.copyWith(fontWeight: FontWeight.w600, letterSpacing: 0),
      titleSmall: text.titleSmall?.copyWith(fontWeight: FontWeight.w600, letterSpacing: 0),
      bodyMedium: text.bodyMedium?.copyWith(letterSpacing: 0),
      bodySmall: text.bodySmall?.copyWith(letterSpacing: 0, color: scheme.onSurfaceVariant),
    ),
    appBarTheme: AppBarTheme(
      backgroundColor: scheme.surface,
      surfaceTintColor: Colors.transparent,
      scrolledUnderElevation: 0,
      titleSpacing: 16,
    ),
    navigationBarTheme: NavigationBarThemeData(
      backgroundColor: scheme.surfaceContainerLow,
      surfaceTintColor: Colors.transparent,
      indicatorColor: scheme.primary.withValues(alpha: 0.16),
      height: 68,
    ),
    navigationRailTheme: NavigationRailThemeData(
      backgroundColor: scheme.surface,
      indicatorColor: scheme.primary.withValues(alpha: 0.16),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        minimumSize: const Size(0, 48),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        minimumSize: const Size(0, 48),
        foregroundColor: scheme.onSurface,
        side: BorderSide(color: scheme.outline),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: scheme.surfaceContainerLow,
      border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(10),
        borderSide: BorderSide(color: scheme.outlineVariant),
      ),
    ),
    snackBarTheme: const SnackBarThemeData(behavior: SnackBarBehavior.floating),
    dividerTheme: DividerThemeData(color: scheme.outlineVariant, thickness: 1, space: 1),
  );
}
