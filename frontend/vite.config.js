import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  // The backend's CORS allows only this origin.
  server: { port: 5173, strictPort: true },
})
