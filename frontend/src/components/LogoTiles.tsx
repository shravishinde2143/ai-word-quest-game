import { useEffect } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import Animated, { useAnimatedStyle, useSharedValue, withDelay, withTiming } from 'react-native-reanimated';

import { colors, spacing } from '@/constants/theme';

const TILE_COLORS = [colors.correct, colors.present, colors.absent];

function Tile({ letter, index }: { letter: string; index: number }) {
  const rotate = useSharedValue(90);
  useEffect(() => {
    rotate.value = withDelay(index * 90, withTiming(0, { duration: 350 }));
  }, [index, rotate]);
  const style = useAnimatedStyle(() => ({
    transform: [{ perspective: 400 }, { rotateX: `${rotate.value}deg` }],
  }));
  return (
    <Animated.View style={[styles.tile, { backgroundColor: TILE_COLORS[index % 3] }, style]}>
      <Text style={styles.letter}>{letter}</Text>
    </Animated.View>
  );
}

/** "AI WORD QUEST" spelled out in flipping Wordle tiles. */
export function LogoTiles() {
  return (
    <View style={styles.wrapper} accessibilityRole="header" accessibilityLabel="AI WORD QUEST">
      {['AI', 'WORD', 'QUEST'].map((word, w) => (
        <View key={word} style={styles.row}>
          {word.split('').map((ch, i) => (
            <Tile key={`${w}-${i}`} letter={ch} index={w * 5 + i} />
          ))}
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: { alignItems: 'center', gap: spacing.xs },
  row: { flexDirection: 'row', gap: spacing.xs },
  tile: { width: 40, height: 40, alignItems: 'center', justifyContent: 'center', borderRadius: 2 },
  letter: { color: colors.textPrimary, fontSize: 22, fontWeight: '800' },
});
