/**
 * JS에서 직접 색이 필요한 곳(@expo/vector-icons의 color prop 등)을 위한 헥스 값.
 * global.css의 @theme(Obsidian 팔레트)와 동일 값을 미러링한다. 클래스명으로 처리 가능한
 * 곳은 NativeWind 클래스를 쓰고, 색 문자열이 필요한 곳에서만 이 토큰을 참조한다.
 */
export const C = {
  background: "#0f0f14",
  surface: "#131318",
  surfaceContainer: "#1f1f24",
  surfaceContainerHigh: "#2a292f",
  surfaceContainerHighest: "#35343a",
  onSurface: "#e4e1e9",
  onSurfaceVariant: "#cbc3d7",
  outline: "#958ea0",
  outlineVariant: "#494454",
  primary: "#d0bcff",
  onPrimary: "#3c0091",
  primaryContainer: "#a078ff",
  onPrimaryContainer: "#340080",
  secondaryContainer: "#464557",
  onSecondaryContainer: "#b5b3c8",
  tertiary: "#ffb869",
  error: "#ffb4ab",
  // Tailwind 기본 팔레트(상태 표시용)
  green400: "#4ade80",
  red500: "#ef4444",
  yellow500: "#eab308",
} as const;
