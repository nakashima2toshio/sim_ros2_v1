import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// ブラウザから見て、画面も API も同じ localhost:5173 にする。
// 別々の番号のまま fetch すると、ブラウザの決まり（CORS）で止められる。
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/ws': { target: 'ws://127.0.0.1:8000', ws: true },
    },
  },
})
