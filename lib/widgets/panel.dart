import 'package:flutter/material.dart';

/// The bordered surface every dashboard section sits on.
class Panel extends StatelessWidget {
  final String? title;
  final String? caption;
  final Widget child;
  final EdgeInsets padding;

  const Panel({
    super.key,
    this.title,
    this.caption,
    required this.child,
    this.padding = const EdgeInsets.all(16),
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Material(
      color: theme.colorScheme.surfaceContainerLow,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(14),
        side: BorderSide(color: theme.colorScheme.outlineVariant),
      ),
      clipBehavior: Clip.antiAlias,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        mainAxisSize: MainAxisSize.min,
        children: [
          if (title != null)
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 14, 16, 0),
              child: Row(
                children: [
                  Expanded(child: Text(title!, style: theme.textTheme.titleSmall)),
                  if (caption != null) Text(caption!, style: theme.textTheme.bodySmall),
                ],
              ),
            ),
          Padding(padding: padding, child: child),
        ],
      ),
    );
  }
}
