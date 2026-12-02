/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./app/templates/**/*.html", "./app/static/js/**/*.js"],
  theme: {
    screens: { sm: "640px", md: "768px", lg: "1024px", xl: "1280px", nav: "1400px", "2xl": "1536px" },
    extend: {
      colors: {
        ink: "#0b0d12",
        brand: {
          DEFAULT: "#2f5bff", // azul eléctrico (texto blanco sobre él: 5.2:1)
          dark: "#2448e0",
          deep: "#1631c9",
          50: "#eef2ff",
          100: "#dbe4ff",
        },
        sun: "#ffd21f",
        mint: { DEFAULT: "#3ddc97", soft: "#d8f7e8", ink: "#0b6b45" },
        rose: { soft: "#ffd9ea" },
        lilac: { DEFAULT: "#c9b6ff", soft: "#ebe3ff" },
      },
      fontFamily: {
        display: ['"Bricolage Grotesque"', "ui-sans-serif", "system-ui", "sans-serif"],
        sans: ['"Inter Tight"', "ui-sans-serif", "system-ui", "-apple-system", "Segoe UI", "sans-serif"],
      },
      keyframes: {
        float: {
          "0%, 100%": { transform: "translateY(0)" },
          "50%": { transform: "translateY(-14px)" },
        },
        "float-alt": {
          "0%, 100%": { transform: "translateY(0) rotate(0deg)" },
          "50%": { transform: "translateY(10px) rotate(4deg)" },
        },
      },
      animation: {
        float: "float 6s ease-in-out infinite",
        "float-slow": "float 9s ease-in-out infinite",
        "float-alt": "float-alt 7s ease-in-out infinite",
      },
    },
  },
  plugins: [],
};
