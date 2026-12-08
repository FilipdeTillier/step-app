import { fileURLToPath } from 'node:url'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Requesty z frontu na /api/* trafiają do backendu (w Dockerze: kontener "api").
// Dzięki temu nie trzeba konfigurować CORS w trybie deweloperskim.
const apiUrl = process.env.VITE_API_PROXY_TARGET ?? 'http://localhost:8000'

// Wspólny kontrakt backend/frontend. Lokalnie: ../common, w Dockerze: /common (volume).
const commonDir = fileURLToPath(new URL('../common', import.meta.url))

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: { '@common': commonDir },
  },
  server: {
    host: true, // nasłuchuj na 0.0.0.0, żeby działało z kontenera
    port: 5173,
    fs: { allow: ['.', commonDir] },
    proxy: {
      '/api': {
        target: apiUrl,
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
