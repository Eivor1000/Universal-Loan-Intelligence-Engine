/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,jsx,ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        navy: {
          DEFAULT: "#0A0F1E",
          800: "#0D1426",
          700: "#111827",
          600: "#1a2235",
        },
        cyan: {
          accent: "#00D4FF",
        },
        amber: {
          risk: "#F59E0B",
        },
        risk: {
          red: "#EF4444",
          green: "#10B981",
          amber: "#F59E0B",
        },
      },
      fontFamily: {
        mono: ['"IBM Plex Mono"', '"DM Mono"', 'monospace'],
        display: ['"Playfair Display"', '"Instrument Serif"', 'serif'],
        sans: ['"Inter"', 'system-ui', 'sans-serif'],
      },
      borderRadius: {
        DEFAULT: '2px',
        sm: '1px',
        md: '2px',
        lg: '4px',
      },
    },
  },
  plugins: [
    require('@tailwindcss/typography'),
  ],
}
