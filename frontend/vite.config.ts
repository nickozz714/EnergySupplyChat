import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

const backendUrl = 'http://localhost:8000'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/klanten': backendUrl,
      '/chat': backendUrl,
      '/instellingen': backendUrl,
      '/gezondheid': backendUrl,
    },
  },
})
