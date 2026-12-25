/** Dark Wordle-style palette and design tokens. */
export const colors = {
  background: '#121213',
  surface: '#1A1A1B',
  tileBorder: '#3A3A3C',
  tileBorderActive: '#565758',
  correct: '#538D4E',
  present: '#B59F3B',
  absent: '#3A3A3C',
  key: '#818384',
  textPrimary: '#FFFFFF',
  textSecondary: '#818384',
  danger: '#E5484D',
  accent: '#538D4E',
} as const;

export const spacing = { xs: 4, sm: 8, md: 12, lg: 16, xl: 24, xxl: 32 } as const;

export const radius = { sm: 4, md: 8, lg: 12, pill: 999 } as const;

export const typography = {
  title: { fontSize: 32, fontWeight: '800' as const, letterSpacing: 2 },
  heading: { fontSize: 20, fontWeight: '700' as const },
  body: { fontSize: 16, fontWeight: '400' as const },
  caption: { fontSize: 13, fontWeight: '500' as const },
};

/** Max content width so the layout stays phone-like on large web screens. */
export const MAX_CONTENT_WIDTH = 500;
