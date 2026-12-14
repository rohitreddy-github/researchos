import typography from "@tailwindcss/typography";

const token = (name) => `rgb(var(--${name}) / <alpha-value>)`;

/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      // Values for both themes are in src/index.css.
      colors: {
        canvas: token("canvas"),
        card: token("card"),
        raised: token("raised"),
        line: token("line"),
        ink: token("ink"),
        muted: token("muted"),
        primary: {
          DEFAULT: token("primary"),
          strong: token("primary-strong"),
          text: token("primary-text"),
          soft: token("primary-soft"),
        },
        success: { DEFAULT: token("success"), text: token("success-text") },
        warning: { DEFAULT: token("warning"), text: token("warning-text") },
        danger: { DEFAULT: token("danger"), text: token("danger-text") },
        marker: token("marker"),
      },
      fontFamily: {
        sans: ["Inter Variable", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono Variable", "ui-monospace", "monospace"],
      },
      keyframes: {
        appear: { from: { opacity: "0" }, to: { opacity: "1" } },
        slide: { from: { transform: "translateX(-100%)" }, to: { transform: "none" } },
      },
      animation: {
        appear: "appear 160ms ease-out",
        slide: "slide 200ms ease-out",
      },
    },
  },
  plugins: [typography],
};
