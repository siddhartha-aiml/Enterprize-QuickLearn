/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Inter"', '"Helvetica Neue"', "Arial", "system-ui", "sans-serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      colors: {
        paper: "var(--paper)",
        "paper-2": "var(--paper-2)",
        surface: "var(--surface)",
        "surface-2": "var(--surface-2)",
        field: "var(--field)",
        ink: "var(--ink)",
        "ink-2": "var(--ink-2)",
        "ink-3": "var(--ink-3)",
        "ink-4": "var(--ink-4)",
        edge: "var(--edge)",
        "edge-strong": "var(--edge-strong)",
        accent: "var(--accent)",
        "jk-yellow": "var(--yellow)",
        "jk-mint": "var(--mint)",
        "jk-blue": "var(--blue)",
        "jk-acid": "var(--acid)",
        "jk-lavender": "var(--lavender)",
        "jk-coral": "var(--coral)",
        "jk-orange": "var(--orange)",
        "jk-cyan": "var(--cyan)",
      },
      boxShadow: {
        "jk-sm": "var(--sh-sm)",
        jk: "var(--sh)",
        "jk-lg": "var(--sh-lg)",
        "jk-xl": "var(--sh-xl)",
      },
      borderRadius: {
        "jk-sm": "6px",
        jk: "10px",
        "jk-lg": "14px",
      },
    },
  },
  plugins: [],
};
