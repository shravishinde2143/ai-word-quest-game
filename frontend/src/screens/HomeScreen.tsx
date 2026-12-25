import { StyleSheet, Text, View } from 'react-native';

import { BackendStatusCard } from '@/components/BackendStatusCard';
import { LogoTiles } from '@/components/LogoTiles';
import { PlayCard } from '@/components/PlayCard';
import { Screen } from '@/components/Screen';
import { DEFAULT_WORD_LENGTH, MAX_ATTEMPTS, WORD_LENGTHS } from '@/constants/game';
import { colors, spacing, typography } from '@/constants/theme';

/** Home: branding and a minimal game launcher (Phase 2). The server-status card only
 *  appears when the backend can't be reached. The full selector design arrives in Phase 3. */
export function HomeScreen() {
  return (
    <Screen>
      <View style={styles.header}>
        <LogoTiles />
        <Text style={styles.tagline}>Guess the AI term in {MAX_ATTEMPTS} tries.</Text>
        <Text style={styles.sub}>
          Word lengths {WORD_LENGTHS[0]}–{WORD_LENGTHS[WORD_LENGTHS.length - 1]} · default {DEFAULT_WORD_LENGTH}
        </Text>
      </View>
      <PlayCard />
      <BackendStatusCard />
    </Screen>
  );
}

const styles = StyleSheet.create({
  header: { alignItems: 'center', gap: spacing.md, marginVertical: spacing.xxl },
  tagline: { ...typography.body, color: colors.textPrimary, textAlign: 'center' },
  sub: { ...typography.caption, color: colors.textSecondary, textAlign: 'center' },
});
