import { Link, useLocalSearchParams } from 'expo-router';
import { useEffect, useMemo, useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';

import { Board } from '@/components/Board';
import { Keyboard } from '@/components/Keyboard';
import { Screen } from '@/components/Screen';
import { WordInfoPanel } from '@/components/WordInfoPanel';
import {
  DEFAULT_DIFFICULTY,
  DEFAULT_WORD_LENGTH,
  DIFFICULTIES,
  DIFFICULTY_LABELS,
  MAX_ATTEMPTS,
  MODE_LABELS,
  WORD_LENGTHS,
} from '@/constants/game';
import { colors, radius, spacing, typography } from '@/constants/theme';
import { formatDuration, useElapsedTime } from '@/hooks/useElapsedTime';
import { type GameOptions, useGame } from '@/hooks/useGame';
import { usePhysicalKeyboard } from '@/hooks/usePhysicalKeyboard';
import type { Difficulty, GameMode } from '@/types/game';
import { keyboardLetterStates } from '@/utils/letterStates';

type Params = { mode?: string; difficulty?: string; length?: string };

/** Route params are untrusted strings: fall back to defaults instead of crashing. */
function parseOptions(params: Params): GameOptions {
  const mode: GameMode = params.mode === 'daily' ? 'daily' : 'unlimited';
  const difficulty = DIFFICULTIES.includes(params.difficulty as Difficulty)
    ? (params.difficulty as Difficulty)
    : DEFAULT_DIFFICULTY;
  const length = Number(params.length);
  const wordLength = WORD_LENGTHS.includes(length) ? length : DEFAULT_WORD_LENGTH;
  return { mode, difficulty, wordLength };
}

export function GameScreen() {
  const { mode, difficulty, length } = useLocalSearchParams<Params>();
  const options = useMemo(() => parseOptions({ mode, difficulty, length }), [mode, difficulty, length]);
  const {
    game,
    input,
    starting,
    startError,
    submitting,
    hintLoading,
    message,
    playable,
    addLetter,
    removeLetter,
    submit,
    requestHint,
    restart,
  } = useGame(options);

  usePhysicalKeyboard({ onLetter: addLetter, onBackspace: removeLetter, onEnter: submit }, playable);

  const elapsed = useElapsedTime(game);
  const letterStates = useMemo(() => keyboardLetterStates(game?.guesses ?? []), [game?.guesses]);
  const finished = game != null && game.status !== 'in_progress';
  // Before the server answers, size the empty board from the requested options.
  const rows = game?.max_attempts ?? MAX_ATTEMPTS;
  const wordLength = game?.word_length ?? options.wordLength;

  // Meaning panel shows the latest guess, or a row the player tapped. A new guess or a new
  // game resets the choice to the latest guess.
  const guesses = game?.guesses ?? [];
  const [pickedRow, setPickedRow] = useState<number | null>(null);
  useEffect(() => setPickedRow(null), [guesses.length, game?.game_id]);
  const shownRow = pickedRow ?? (guesses.length > 0 ? guesses.length - 1 : null);
  const shownGuess = shownRow != null ? (guesses[shownRow] ?? null) : null;
  // After the game ends the answer card takes the space; show a meaning only on request.
  const showInfo = game != null && (!finished || pickedRow != null);

  return (
    <Screen scroll={false}>
      <View style={styles.header}>
        <Link href="/" style={styles.back} accessibilityRole="link">
          ‹ Home
        </Link>
        <Text style={styles.subtitle}>
          {MODE_LABELS[options.mode]} · {DIFFICULTY_LABELS[options.difficulty]} · {wordLength} letters
        </Text>
        {game && (
          <Text style={styles.subtitle}>
            Attempt {Math.min(game.attempts_used + (finished ? 0 : 1), game.max_attempts)} of {game.max_attempts}
            {'  ·  '}
            <Text
              style={styles.timer}
              accessibilityLabel={`${finished ? 'Final time' : 'Time'} ${formatDuration(elapsed)}`}
            >
              ⏱ {formatDuration(elapsed)}
            </Text>
          </Text>
        )}
      </View>

      {startError ? (
        <View style={styles.center}>
          <Text style={styles.error} accessibilityLiveRegion="assertive">
            {startError}
          </Text>
          <Button label="Try again" onPress={restart} />
        </View>
      ) : (
        <Board
          rows={rows}
          wordLength={wordLength}
          guesses={guesses}
          currentInput={input}
          active={playable}
          selectedRow={showInfo ? shownRow : null}
          onRowPress={setPickedRow}
        />
      )}

      <View style={styles.status} accessibilityLiveRegion="polite">
        {starting && !startError && <ActivityIndicator color={colors.textSecondary} />}
        {submitting && <ActivityIndicator color={colors.textSecondary} />}
        {message && !submitting && (
          <Text style={message.tone === 'error' ? styles.error : styles.info}>{message.text}</Text>
        )}
      </View>

      {showInfo && game && (
        <WordInfoPanel
          guess={shownGuess}
          hints={game.hints}
          hintsRemaining={game.hints_remaining}
          canRequestHint={playable && !submitting}
          hintLoading={hintLoading}
          onRequestHint={requestHint}
        />
      )}

      {finished && game?.answer ? (
        <View style={styles.result}>
          <Text style={styles.answerWord}>{game.answer.word}</Text>
          <Text style={styles.category}>{game.answer.category}</Text>
          <Text style={styles.body}>{game.answer.definition}</Text>
          <Text style={styles.example}>“{game.answer.example_sentence}”</Text>
          <View style={styles.actions}>
            {game.mode === 'unlimited' ? (
              <Button label="New game" onPress={restart} />
            ) : (
              <Text style={styles.subtitle}>A new daily puzzle arrives at midnight UTC.</Text>
            )}
          </View>
        </View>
      ) : (
        !startError && (
          <Keyboard
            letterStates={letterStates}
            onLetter={addLetter}
            onEnter={submit}
            onBackspace={removeLetter}
            disabled={!playable || submitting}
          />
        )
      )}
    </Screen>
  );
}

function Button({ label, onPress }: { label: string; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} accessibilityRole="button" style={({ pressed }) => [styles.button, pressed && { opacity: 0.8 }]}>
      <Text style={styles.buttonText}>{label}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  header: { alignItems: 'center', gap: spacing.xs, marginBottom: spacing.md },
  back: { ...typography.body, color: colors.textSecondary, alignSelf: 'flex-start' },
  subtitle: { ...typography.caption, color: colors.textSecondary, textAlign: 'center' },
  timer: { color: colors.textPrimary, fontVariant: ['tabular-nums'] },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: spacing.lg },
  status: { minHeight: 32, alignItems: 'center', justifyContent: 'center', marginVertical: spacing.sm },
  info: { ...typography.body, color: colors.textPrimary, textAlign: 'center', fontWeight: '700' },
  error: { ...typography.body, color: colors.danger, textAlign: 'center' },
  result: {
    gap: spacing.sm,
    padding: spacing.lg,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: colors.tileBorder,
    backgroundColor: colors.surface,
  },
  answerWord: { ...typography.heading, color: colors.correct, letterSpacing: 2, textAlign: 'center' },
  category: { ...typography.caption, color: colors.textSecondary, textAlign: 'center' },
  body: { ...typography.body, color: colors.textPrimary },
  example: { ...typography.body, color: colors.textSecondary, fontStyle: 'italic' },
  actions: { alignItems: 'center', marginTop: spacing.sm },
  button: {
    backgroundColor: colors.accent,
    paddingHorizontal: spacing.xl,
    paddingVertical: spacing.md,
    borderRadius: radius.md,
  },
  buttonText: { color: colors.textPrimary, fontWeight: '700', fontSize: 16 },
});
