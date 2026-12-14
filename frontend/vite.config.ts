import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],

  // Base path for assets (adjust if deploying to subdirectory)
  base: '/',

  // Development server configuration
  server: {
    proxy: {
      '/api': {
        target: process.env.VITE_API_BASE_URL || 'http://localhost:8000',
        changeOrigin: true,
        secure: false, // Allow self-signed certificates in development
      }
    }
  },

  // Production build configuration
  build: {
    // Output directory (relative to project root)
    outDir: 'dist',

    // Generate source maps for debugging (disable for production)
    sourcemap: false,

    // Minification
    minify: 'esbuild', // Fast and effective (alternative: 'terser' for more aggressive)

    // Target browsers (modern browsers)
    target: 'es2015',

    // Chunk size warning limit (500 KB)
    chunkSizeWarningLimit: 500,

    // Rollup options for chunk splitting
    rollupOptions: {
      output: {
        // Manual chunk splitting for better caching
        manualChunks: {
          // Core React libraries
          'vendor-react': ['react', 'react-dom'],

          // Chart library (large dependency)
          'vendor-charts': ['recharts'],

          // Excel export library
          'vendor-xlsx': ['xlsx'],
        },

        // Asset file naming patterns
        assetFileNames: (assetInfo) => {
          const info = assetInfo.name.split('.')
          const ext = info[info.length - 1]

          if (/\.(png|jpe?g|gif|svg|ico|webp)$/i.test(assetInfo.name)) {
            return `assets/images/[name]-[hash][extname]`
          }

          if (/\.(woff2?|ttf|otf|eot)$/i.test(assetInfo.name)) {
            return `assets/fonts/[name]-[hash][extname]`
          }

          if (/\.css$/i.test(assetInfo.name)) {
            return `assets/css/[name]-[hash][extname]`
          }

          return `assets/[name]-[hash][extname]`
        },

        // JavaScript chunk naming
        chunkFileNames: 'assets/js/[name]-[hash].js',
        entryFileNames: 'assets/js/[name]-[hash].js',
      }
    },

    // Clear output directory before build
    emptyOutDir: true,

    // Report compressed size (useful for monitoring bundle size)
    reportCompressedSize: true,
  },

  // Preview server configuration (for testing production build locally)
  preview: {
    port: 4173,
    strictPort: false,
  }
})
