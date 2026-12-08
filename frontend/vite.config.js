import process from 'node:process'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

const backend = process.env.PATHWISE_BACKEND_URL || 'http://127.0.0.1:8000'
const proxy = Object.fromEntries(
  ['/api', '/accounts', '/resumes', '/matches', '/feedback', '/admin', '/static'].map(
    (path) => [path, backend],
  ),
)

export default defineConfig({
  plugins: [react()],
  server: { proxy },
  preview: { proxy },
})
