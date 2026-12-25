import type { PropsWithChildren } from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { colors, MAX_CONTENT_WIDTH, spacing } from '@/constants/theme';

/** Safe-area, dark background and a centred max-width column for web/tablets. */
export function Screen({ children, scroll = true }: PropsWithChildren<{ scroll?: boolean }>) {
  return (
    <SafeAreaView style={styles.safe} edges={['top', 'bottom', 'left', 'right']}>
      {scroll ? (
        <ScrollView contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">
          <View style={styles.column}>{children}</View>
        </ScrollView>
      ) : (
        // Fixed to the window: children that flex (like the game board) shrink to fit
        // instead of pushing content below the screen edge.
        <View style={[styles.scroll, styles.fixed]}>
          <View style={[styles.column, styles.fixed]}>{children}</View>
        </View>
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.background },
  scroll: { flexGrow: 1, alignItems: 'center', paddingHorizontal: spacing.lg, paddingVertical: spacing.xl },
  column: { width: '100%', maxWidth: MAX_CONTENT_WIDTH, flexGrow: 1 },
  fixed: { flex: 1, minHeight: 0 },
});
