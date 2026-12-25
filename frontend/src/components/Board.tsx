import { useState } from 'react';
import { type LayoutChangeEvent, Pressable, StyleSheet, Text, View } from 'react-native';

import { colors, radius } from '@/constants/theme';
import type { GuessResult } from '@/types/api';
import type { TileState } from '@/types/game';

const GAP = 5;
const MAX_TILE = 62;
const MIN_TILE = 18;

interface BoardProps {
  rows: number; // max attempts
  wordLength: number; // columns – any supported length, never assumed
  guesses: readonly GuessResult[];
  currentInput: string;
  active: boolean; // whether the current row is accepting input
  selectedRow?: number | null; // highlighted guessed row (its meaning is shown)
  onRowPress?: (index: number) => void; // tap a guessed row
}

/**
 * A rows × wordLength grid. Tile size is computed from the space the board actually gets,
 * so 4-letter and 10-letter boards both fit phones, tablets and desktop browsers.
 */
export function Board({ rows, wordLength, guesses, currentInput, active, selectedRow, onRowPress }: BoardProps) {
  const [area, setArea] = useState({ width: 0, height: 0 });
  const onLayout = (e: LayoutChangeEvent) => {
    const { width, height } = e.nativeEvent.layout;
    setArea((prev) => (prev.width === width && prev.height === height ? prev : { width, height }));
  };

  const tile = Math.floor(
    Math.max(
      MIN_TILE,
      Math.min(
        MAX_TILE,
        (area.width - GAP * (wordLength - 1)) / wordLength,
        (area.height - GAP * (rows - 1)) / rows,
      ),
    ),
  );

  return (
    <View style={styles.area} onLayout={onLayout} accessibilityLabel="Game board">
      {area.width > 0 && (
        <View style={{ gap: GAP }}>
          {Array.from({ length: rows }, (_, r) => {
            const submitted = guesses[r];
            const isCurrent = active && r === guesses.length;
            const letters = submitted ? submitted.guess : isCurrent ? currentInput : '';
            const cells = Array.from({ length: wordLength }, (_, c): { letter: string; state: TileState } => ({
              letter: letters[c] ?? '',
              state: submitted?.result[c] ?? (letters[c] ? 'pending' : 'empty'),
            }));
            return (
              <Row
                key={r}
                index={r}
                cells={cells}
                size={tile}
                selected={submitted != null && selectedRow === r}
                onPress={submitted && onRowPress ? () => onRowPress(r) : undefined}
              />
            );
          })}
        </View>
      )}
    </View>
  );
}

function Row({
  index,
  cells,
  size,
  selected,
  onPress,
}: {
  index: number;
  cells: { letter: string; state: TileState }[];
  size: number;
  selected: boolean;
  onPress?: () => void;
}) {
  const label = cells.some((c) => c.letter)
    ? `Row ${index + 1}: ${cells.map((c) => `${c.letter || 'blank'}${stateLabel(c.state)}`).join(', ')}`
    : `Row ${index + 1}: empty`;
  const tiles = cells.map((cell, i) => <Tile key={i} {...cell} size={size} />);
  if (!onPress) {
    return (
      <View style={[styles.row, { gap: GAP }]} accessible accessibilityLabel={label}>
        {tiles}
      </View>
    );
  }
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      accessibilityLabel={`${label}. Show meaning`}
      accessibilityState={{ selected }}
      style={({ pressed }) => [
        styles.row,
        { gap: GAP },
        styles.pressableRow,
        selected && styles.selectedRow,
        pressed && { opacity: 0.8 },
      ]}
    >
      {tiles}
    </Pressable>
  );
}

function Tile({ letter, state, size }: { letter: string; state: TileState; size: number }) {
  const scored = state === 'correct' || state === 'present' || state === 'absent';
  return (
    <View
      style={[
        styles.tile,
        { width: size, height: size },
        scored
          ? { backgroundColor: TILE_BG[state], borderColor: TILE_BG[state] }
          : { borderColor: state === 'pending' ? colors.tileBorderActive : colors.tileBorder },
      ]}
    >
      <Text style={[styles.letter, { fontSize: Math.round(size * 0.55) }]}>{letter}</Text>
    </View>
  );
}

const TILE_BG = { correct: colors.correct, present: colors.present, absent: colors.absent } as const;

function stateLabel(state: TileState): string {
  switch (state) {
    case 'correct':
      return ' correct';
    case 'present':
      return ' in the word, wrong place';
    case 'absent':
      return ' not in the word';
    default:
      return '';
  }
}

const styles = StyleSheet.create({
  area: { flex: 1, minHeight: 0, alignItems: 'center', justifyContent: 'center', width: '100%' },
  row: { flexDirection: 'row' },
  // Same footprint selected or not, so selecting a row never shifts the board.
  pressableRow: { borderRadius: radius.sm / 2, outlineWidth: 2, outlineColor: 'transparent', outlineStyle: 'solid' },
  selectedRow: { outlineColor: colors.key },
  tile: {
    borderWidth: 2,
    borderRadius: radius.sm / 2,
    alignItems: 'center',
    justifyContent: 'center',
  },
  letter: { color: colors.textPrimary, fontWeight: '800' },
});
