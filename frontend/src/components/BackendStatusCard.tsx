import { Pressable, StyleSheet, Text, View } from 'react-native';

import { colors, radius, spacing, typography } from '@/constants/theme';
import { useBackendStatus } from '@/hooks/useBackendStatus';

/**
 * Hidden while the game server is reachable. If it can't be reached, shows a short
 * player-facing message with Retry (plus the start command in development builds), so
 * Play doesn't fail without explanation.
 */
export function BackendStatusCard() {
  const { state, retry } = useBackendStatus();
  if (state.status !== 'offline') return null;

  return (
    <View style={styles.card} accessibilityLiveRegion="polite" accessibilityRole="alert">
      <View style={styles.row}>
        <View style={styles.dot} />
        <Text style={styles.text}>Can't reach the game server. Check your connection and try again.</Text>
      </View>
      {__DEV__ && (
        <Text style={styles.muted}>
          Dev: {state.message} Start the backend with: uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
        </Text>
      )}
      <Pressable onPress={retry} style={styles.button} accessibilityRole="button">
        <Text style={styles.buttonText}>Retry</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    borderWidth: 1, borderColor: colors.danger, borderRadius: radius.md,
    padding: spacing.lg, gap: spacing.md, backgroundColor: colors.surface,
  },
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  dot: { width: 10, height: 10, borderRadius: radius.pill, backgroundColor: colors.danger },
  text: { ...typography.body, color: colors.textPrimary, flexShrink: 1 },
  muted: { ...typography.caption, color: colors.textSecondary, flexShrink: 1 },
  button: {
    alignSelf: 'flex-start', backgroundColor: colors.key, paddingHorizontal: spacing.lg,
    paddingVertical: spacing.sm, borderRadius: radius.sm,
  },
  buttonText: { color: colors.textPrimary, fontWeight: '700' },
});
