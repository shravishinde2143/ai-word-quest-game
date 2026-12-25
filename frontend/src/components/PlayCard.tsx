import { useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { DIFFICULTIES, DIFFICULTY_LABELS, WORD_LENGTHS } from '@/constants/game';
import { colors, radius, spacing, typography } from '@/constants/theme';
import { DEFAULT_SETTINGS, loadSettings, saveSettings } from '@/storage/storage';
import type { GameMode, GameSettings } from '@/types/game';

/** Minimal Phase 2 launcher: pick difficulty and word length, then start a game.
 *  (Phase 3 replaces this with the full home/selector design.) */
export function PlayCard() {
  const router = useRouter();
  const [settings, setSettings] = useState<GameSettings>(DEFAULT_SETTINGS);

  useEffect(() => {
    let alive = true;
    void loadSettings().then((s) => {
      if (!alive) return;
      setSettings({
        difficulty: DIFFICULTIES.includes(s.difficulty) ? s.difficulty : DEFAULT_SETTINGS.difficulty,
        wordLength: WORD_LENGTHS.includes(s.wordLength) ? s.wordLength : DEFAULT_SETTINGS.wordLength,
      });
    });
    return () => {
      alive = false;
    };
  }, []);

  const update = (patch: Partial<GameSettings>) => {
    const next = { ...settings, ...patch };
    setSettings(next);
    void saveSettings(next);
  };

  const play = (mode: GameMode) =>
    router.push({
      pathname: '/game',
      params: { mode, difficulty: settings.difficulty, length: String(settings.wordLength) },
    });

  return (
    <View style={styles.card}>
      <Text style={styles.title}>Play</Text>

      <Text style={styles.label}>Difficulty</Text>
      <View style={styles.chips}>
        {DIFFICULTIES.map((d) => (
          <Chip key={d} label={DIFFICULTY_LABELS[d]} selected={settings.difficulty === d} onPress={() => update({ difficulty: d })} />
        ))}
      </View>

      <Text style={styles.label}>Word length</Text>
      <View style={styles.chips}>
        {WORD_LENGTHS.map((n) => (
          <Chip key={n} label={String(n)} selected={settings.wordLength === n} onPress={() => update({ wordLength: n })} />
        ))}
      </View>

      <View style={styles.buttons}>
        <Pressable style={[styles.button, styles.primary]} onPress={() => play('unlimited')} accessibilityRole="button">
          <Text style={styles.buttonText}>Play Unlimited</Text>
        </Pressable>
        <Pressable style={[styles.button, styles.secondary]} onPress={() => play('daily')} accessibilityRole="button">
          <Text style={styles.buttonText}>Daily Challenge</Text>
        </Pressable>
      </View>
    </View>
  );
}

function Chip({ label, selected, onPress }: { label: string; selected: boolean; onPress: () => void }) {
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="radio"
      accessibilityState={{ selected }}
      style={[styles.chip, selected && styles.chipSelected]}
    >
      <Text style={[styles.chipText, selected && styles.chipTextSelected]}>{label}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    borderWidth: 1,
    borderColor: colors.tileBorder,
    borderRadius: radius.md,
    padding: spacing.lg,
    gap: spacing.sm,
    backgroundColor: colors.surface,
    marginBottom: spacing.lg,
  },
  title: { ...typography.heading, color: colors.textPrimary },
  label: { ...typography.caption, color: colors.textSecondary, marginTop: spacing.xs },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
  chip: {
    borderWidth: 1,
    borderColor: colors.tileBorder,
    borderRadius: radius.pill,
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.xs + 2,
  },
  chipSelected: { backgroundColor: colors.correct, borderColor: colors.correct },
  chipText: { ...typography.caption, color: colors.textSecondary },
  chipTextSelected: { color: colors.textPrimary, fontWeight: '700' },
  buttons: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm, marginTop: spacing.md },
  button: { flexGrow: 1, alignItems: 'center', paddingVertical: spacing.md, borderRadius: radius.md },
  primary: { backgroundColor: colors.accent },
  secondary: { backgroundColor: colors.key },
  buttonText: { color: colors.textPrimary, fontWeight: '700', fontSize: 16 },
});
