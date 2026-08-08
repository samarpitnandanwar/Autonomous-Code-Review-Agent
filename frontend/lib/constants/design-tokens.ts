/**
 * CodeGuardian AI design tokens.
 * Keep colors restrained and consistent across the design system.
 */

export const colors = {
  background: "#0B1020",
  surface: "#111827",
  card: "#172033",
  border: "#263247",
  primary: "#3B82F6",
  primaryHover: "#2563EB",
  success: "#22C55E",
  warning: "#F59E0B",
  danger: "#EF4444",
  text: "#F8FAFC",
  muted: "#94A3B8",
} as const;

export const typography = {
  pageTitle: "text-2xl font-semibold tracking-tight text-text sm:text-3xl",
  sectionTitle: "text-lg font-semibold tracking-tight text-text",
  cardTitle: "text-sm font-medium text-text",
  body: "text-sm leading-relaxed text-text",
  caption: "text-xs text-muted",
  label: "text-xs font-medium uppercase tracking-wide text-muted",
  code: "font-mono text-sm text-text",
  badge: "text-xs font-medium",
} as const;

export const chartPalette = {
  primary: colors.primary,
  success: colors.success,
  warning: colors.warning,
  danger: colors.danger,
  muted: colors.muted,
  secondary: "#60A5FA",
  tertiary: "#34D399",
  quaternary: "#A78BFA",
} as const;
