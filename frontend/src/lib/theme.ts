import { create } from "zustand";

export type Theme = "light" | "dark" | "system";

const media = window.matchMedia("(prefers-color-scheme: dark)");

function stored(): Theme {
  const value = localStorage.getItem("theme");
  return value === "light" || value === "dark" ? value : "system";
}

const isDark = (theme: Theme) => (theme === "system" ? media.matches : theme === "dark");

interface ThemeState {
  theme: Theme;
  dark: boolean;
  setTheme: (theme: Theme) => void;
}

export const useTheme = create<ThemeState>()((set) => ({
  theme: stored(),
  dark: isDark(stored()),
  setTheme: (theme) => {
    localStorage.setItem("theme", theme);
    apply(theme);
    set({ theme, dark: isDark(theme) });
  },
}));

function apply(theme: Theme) {
  document.documentElement.classList.toggle("dark", isDark(theme));
}

media.addEventListener("change", () => {
  const { theme } = useTheme.getState();
  apply(theme);
  useTheme.setState({ dark: isDark(theme) });
});
