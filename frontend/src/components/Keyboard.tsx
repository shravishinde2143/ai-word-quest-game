import { memo } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { colors, radius, spacing } from '@/constants/theme';
import type { LetterState } from '@/types/game';

const ROWS: readonly (readonly string[])[] = [
  'QWERTYUIOP'.split(''),
  'ASDFGHJKL'.split(''),
  ['ENTER', ...'ZXCVBNM'.split(''), 'BACK'],
];

const KEY_BG: Record<LetterState, string> = {
  correct: colors.correct,
  present: colors.present,
  absent: colors.absent,
};

interface KeyboardProps {
  letterStates: Record<string, LetterState>;
  onLetter: (letter: string) => void;
  onEnter: () => void;
  onBackspace: () => void;
  disabled?: boolean;
}

/** On-screen QWERTY keyboard; keys take the best colour each letter has earned so far. */
export const Keyboard = memo(function Keyboard({
  letterStates,
  onLetter,
  onEnter,
  onBackspace,
  disabled = false,
}: KeyboardProps) {
  return (
    <View style={styles.keyboard} accessibilityLabel="Keyboard">
      {ROWS.map((row, r) => (
        <View key={r} style={styles.row}>
          {r === 1 && <View style={styles.halfSpacer} />}
          {row.map((key) => {
            const wide = key === 'ENTER' || key === 'BACK';
            const state = wide ? undefined : letterStates[key];
            const onPress = key === 'ENTER' ? onEnter : key === 'BACK' ? onBackspace : () => onLetter(key);
            return (
              <Pressable
                key={key}
                onPress={onPress}
                disabled={disabled}
                accessibilityRole="button"
                accessibilityLabel={
                  key === 'BACK' ? 'Delete letter' : key === 'ENTER' ? 'Submit guess' : `${key}${state ? `, ${state}` : ''}`
                }
                accessibilityState={{ disabled }}
                style={({ pressed }) => [
                  styles.key,
                  wide && styles.wideKey,
                  { backgroundColor: state ? KEY_BG[state] : colors.key },
                  (pressed || disabled) && styles.dimmed,
                ]}
              >
                <Text style={[styles.label, wide && styles.wideLabel]}>{key === 'BACK' ? '⌫' : key}</Text>
              </Pressable>
            );
          })}
          {r === 1 && <View style={styles.halfSpacer} />}
        </View>
      ))}
    </View>
  );
});

const styles = StyleSheet.create({
  keyboard: { width: '100%', gap: spacing.sm, paddingTop: spacing.sm },
  row: { flexDirection: 'row', justifyContent: 'center', gap: 6 },
  halfSpacer: { flex: 0.5, maxWidth: 22 },
  key: {
    flex: 1,
    maxWidth: 44,
    height: 54,
    borderRadius: radius.sm,
    alignItems: 'center',
    justifyContent: 'center',
  },
  wideKey: { flex: 1.5, maxWidth: 66 },
  dimmed: { opacity: 0.6 },
  label: { color: colors.textPrimary, fontSize: 16, fontWeight: '700' },
  wideLabel: { fontSize: 12 },
});
