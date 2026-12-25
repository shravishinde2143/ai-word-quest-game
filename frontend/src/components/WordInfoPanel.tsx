import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';

import { colors, radius, spacing, typography } from '@/constants/theme';
import type { GuessResult, HintInfo } from '@/types/api';

interface WordInfoPanelProps {
  /** The guessed word whose meaning to show (latest guess, or the row the player tapped). */
  guess: GuessResult | null;
  hints: readonly HintInfo[];
  hintsRemaining: number;
  canRequestHint: boolean;
  hintLoading: boolean;
  onRequestHint: () => void;
}

/** Under the board: the hint (once used) and the meaning of a guessed word. */
export function WordInfoPanel({
  guess,
  hints,
  hintsRemaining,
  canRequestHint,
  hintLoading,
  onRequestHint,
}: WordInfoPanelProps) {
  const showHintButton = canRequestHint && hintsRemaining > 0;
  return (
    <View style={styles.panel}>
      {hints.map((hint, i) => (
        <View key={i} accessibilityLiveRegion="polite">
          <Text style={styles.label}>{hint.source === 'ai' ? '💡 AI hint' : '💡 Hint'}</Text>
          <Text style={styles.body}>{hint.text}</Text>
        </View>
      ))}

      {guess ? (
        <View accessibilityLiveRegion="polite">
          <Text style={styles.label}>
            <Text style={styles.word}>{guess.guess}</Text>
            {guess.category ? ` · ${guess.category}` : ''}
          </Text>
          <Text style={styles.body} numberOfLines={3}>
            {guess.definition ?? 'No meaning stored for this word.'}
          </Text>
        </View>
      ) : (
        hints.length === 0 && <Text style={styles.muted}>Guess a word to see what it means.</Text>
      )}

      {showHintButton && (
        <Pressable
          onPress={onRequestHint}
          disabled={hintLoading}
          accessibilityRole="button"
          accessibilityLabel={`Get a hint. ${hintsRemaining} left.`}
          style={({ pressed }) => [styles.hintButton, (pressed || hintLoading) && { opacity: 0.7 }]}
        >
          {hintLoading ? (
            <ActivityIndicator size="small" color={colors.textPrimary} />
          ) : (
            <Text style={styles.hintButtonText}>
              💡 Get a hint ({hintsRemaining} left)
            </Text>
          )}
        </Pressable>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  panel: {
    gap: spacing.sm,
    padding: spacing.md,
    marginBottom: spacing.sm,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: colors.tileBorder,
    backgroundColor: colors.surface,
  },
  label: { ...typography.caption, color: colors.textSecondary },
  word: { color: colors.textPrimary, fontWeight: '800', letterSpacing: 1 },
  body: { ...typography.caption, fontSize: 14, color: colors.textPrimary },
  muted: { ...typography.caption, color: colors.textSecondary, textAlign: 'center' },
  hintButton: {
    alignSelf: 'center',
    minHeight: 36,
    justifyContent: 'center',
    paddingHorizontal: spacing.lg,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: colors.present,
  },
  hintButtonText: { ...typography.caption, color: colors.textPrimary, fontWeight: '700' },
});
