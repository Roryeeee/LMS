import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Polling: file-change events don't cross the Windows -> Docker bind mount, so Vite would
// otherwise keep serving stale copies of edited files.
// Proxy: the browser only ever talks to this origin, so the httpOnly refresh cookie is same-site
// and no CORS is needed. `xfwd` lets Django see the real client IP for rate limiting.
export default defineConfig({
  plugins: [react()],
  build: {
    rollupOptions: { output: { manualChunks: (id) => {
      if (!id.includes('node_modules')) return
      if (/node_modules\/(react|react-dom|react-router|react-router-dom|scheduler|@remix-run)\//.test(id)) return 'react'
      if (/node_modules\/(motion|framer-motion|motion-dom|motion-utils)\//.test(id)) return 'motion'
      if (/node_modules\/(@tanstack|axios)\//.test(id)) return 'data'
    } } },
  },
  test: { environment: 'jsdom', globals: false },
  server: {
    host: true,
    watch: { usePolling: true, interval: 300 },
    proxy: { '/api': { target: process.env.API_PROXY_TARGET || 'http://backend:8000', changeOrigin: false, xfwd: true } },
  },
})
