/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        teal: {
          DEFAULT: '#008080',
          50: '#e6fffa',
          100: '#b2f5ea',
          200: '#81e6d9',
          300: '#4fd1c5',
          400: '#38b2ac',
          500: '#008080',
          600: '#006666',
          700: '#004d4d',
          800: '#003333',
          900: '#001a1a',
          950: '#000d0d',
          glow: '#00f0ff',
          neon: '#00ffd5',
        },
        amber: {
          DEFAULT: '#FFBF00',
          400: '#fbbf24',
          500: '#FFBF00',
          600: '#d97706',
          glow: '#ffd700',
        },
        slate: {
          panel: '#0a0f18',
          panelDark: '#060a10',
          border: '#12212e',
          borderGlow: '#00808066',
          deep: '#2F4F4F',
        },
        hud: {
          bg: '#030609',
          card: 'rgba(8, 14, 22, 0.75)',
          cardHover: 'rgba(12, 20, 32, 0.88)',
          glass: 'rgba(0, 128, 128, 0.06)',
          alert: '#ff3366',
          success: '#00ffaa',
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['"Roboto Mono"', '"JetBrains Mono"', 'monospace'],
        display: ['Orbitron', 'Inter', 'sans-serif'],
      },
      boxShadow: {
        'hud-glow': '0 0 15px rgba(0, 240, 255, 0.2), 0 0 30px rgba(0, 128, 128, 0.1)',
        'hud-glow-strong': '0 0 20px rgba(0, 240, 255, 0.35), 0 0 40px rgba(0, 128, 128, 0.15)',
        'hud-teal': '0 0 20px rgba(0, 128, 128, 0.35)',
        'hud-amber': '0 0 20px rgba(255, 191, 0, 0.35)',
        'hud-card': '0 8px 40px 0 rgba(0, 0, 0, 0.5)',
        'hud-inner': 'inset 0 0 20px rgba(0, 128, 128, 0.06)',
        'glass': '0 8px 32px rgba(0, 0, 0, 0.4), inset 0 1px 0 rgba(255, 255, 255, 0.03)',
      },
      animation: {
        'pulse-fast': 'pulse 1.2s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'spin-slow': 'spin 20s linear infinite',
        'spin-reverse': 'spin 25s linear infinite reverse',
        'scanline': 'scanline 8s linear infinite',
        'reticle-pulse': 'reticle 2s ease-in-out infinite',
        'float': 'float 4s ease-in-out infinite',
        'shimmer': 'shimmer 3s ease-in-out infinite',
        'glow-pulse': 'glow-pulse 2.5s ease-in-out infinite',
        'breath': 'breath 3s ease-in-out infinite',
        'gradient-flow': 'gradient-flow 4s ease infinite',
        'border-glow': 'border-glow 3s ease-in-out infinite',
        'fade-in-up': 'fade-in-up 0.5s ease-out both',
        'slide-in-right': 'slide-in-right 0.4s ease-out both',
      },
      keyframes: {
        'float': {
          '0%, 100%': { transform: 'translateY(0)' },
          '50%': { transform: 'translateY(-4px)' },
        },
        'shimmer': {
          '0%': { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
        'glow-pulse': {
          '0%, 100%': { opacity: 0.6 },
          '50%': { opacity: 1 },
        },
        'breath': {
          '0%, 100%': { opacity: 0.4, transform: 'scale(1)' },
          '50%': { opacity: 1, transform: 'scale(1.1)' },
        },
        'gradient-flow': {
          '0%': { backgroundPosition: '0% 50%' },
          '50%': { backgroundPosition: '100% 50%' },
          '100%': { backgroundPosition: '0% 50%' },
        },
        'border-glow': {
          '0%, 100%': { borderColor: 'rgba(0, 240, 255, 0.15)' },
          '50%': { borderColor: 'rgba(0, 240, 255, 0.4)' },
        },
        'fade-in-up': {
          from: { opacity: 0, transform: 'translateY(8px)' },
          to: { opacity: 1, transform: 'translateY(0)' },
        },
        'slide-in-right': {
          from: { opacity: 0, transform: 'translateX(16px)' },
          to: { opacity: 1, transform: 'translateX(0)' },
        },
        'spin-reverse': {
          '0%': { transform: 'rotate(0deg)' },
          '100%': { transform: 'rotate(-360deg)' },
        },
        'scanline': {
          '0%': { transform: 'translateY(-100%)' },
          '100%': { transform: 'translateY(1000%)' },
        },
        'reticle': {
          '0%, 100%': { transform: 'scale(1)', opacity: 0.8 },
          '50%': { transform: 'scale(1.08)', opacity: 1 },
        }
      },
      backgroundSize: {
        '200%': '200% 200%',
      }
    },
  },
  plugins: [],
}
