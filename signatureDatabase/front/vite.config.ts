import { defineConfig } from 'vite';
import react, { reactCompilerPreset } from '@vitejs/plugin-react';
import babel from '@rolldown/plugin-babel';
import tailwindcss from "@tailwindcss/vite";

// Адрес Django в режиме разработки (python manage.py runserver)
const backendUrl = process.env.VITE_BACKEND_URL ?? "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    babel({ presets: [reactCompilerPreset()] })
  ],
  server: {
    // Как Nginx в проде: /api и /admin уходят на Django, фронт работает с относительными путями
    proxy: {
      "/api": backendUrl,
      "/admin": backendUrl,
    },
  },
})
