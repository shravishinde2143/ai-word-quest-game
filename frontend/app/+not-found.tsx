import { Link, Stack } from 'expo-router';
import { StyleSheet, Text } from 'react-native';

import { Screen } from '@/components/Screen';
import { colors, spacing, typography } from '@/constants/theme';

export default function NotFound() {
  return (
    <Screen scroll={false}>
      <Stack.Screen options={{ title: 'Not found' }} />
      <Text style={styles.title}>This screen doesn't exist.</Text>
      <Link href="/" style={styles.link}>Back to home</Link>
    </Screen>
  );
}

const styles = StyleSheet.create({
  title: { ...typography.heading, color: colors.textPrimary, marginBottom: spacing.lg },
  link: { ...typography.body, color: colors.correct },
});
