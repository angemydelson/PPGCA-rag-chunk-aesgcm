/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      screens: {
        xs: "420px",
      },
      colors: {
        "uffs-green": "var(--uffs-green)",
        "uffs-green-light": "var(--uffs-green-light)",
        "uffs-green-dark": "var(--uffs-green-dark)",
        /* Marca fixa para fundos (não inverte no dark) */
        "uffs-navy": "#0F172A",
        "uffs-slate": "#1E293B",
        "uffs-blue": "#0F172A",
        "uffs-light": "var(--page-bg)",
        surface: {
          DEFAULT: "var(--surface)",
          raised: "var(--surface-raised)",
          muted: "var(--surface-muted)",
        },
        border: {
          DEFAULT: "var(--border)",
          strong: "var(--border-strong)",
        },
        "text-primary": "var(--text-primary)",
        "text-secondary": "var(--text-secondary)",
        "text-muted": "var(--text-muted)",
        "text-caption": "var(--text-caption)",
        "on-dark": "#F8FAFC",
        "on-dark-muted": "#E2E8F0",
        "on-dark-subtle": "#CBD5E1",
      },
      fontFamily: {
        sans: ["Fira Sans", "Source Sans 3", "Segoe UI", "system-ui", "sans-serif"],
        display: ["Fira Sans", "Outfit", "system-ui", "sans-serif"],
      },
      animation: {
        "pulse-slow": "pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite",
        "fade-in": "fadeIn 0.5s ease-out",
        "slide-up": "slideUp 0.5s ease-out",
      },
      keyframes: {
        fadeIn: {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        slideUp: {
          "0%": { opacity: "0", transform: "translateY(12px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
      },
    },
  },
  plugins: [],
};
