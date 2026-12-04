/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          900: '#0a1128',
          800: '#0f1e3d',
          700: '#16294d',
          600: '#1e3a5f',
        },
        brand: {
          DEFAULT: '#2563eb',
          dark: '#1d4ed8',
          light: '#3b82f6',
        },
      },
    },
  },
  plugins: [],
}
