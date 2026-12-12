# Frontend Production Build Configuration

**Phase:** 10 - Installation & Packaging  
**Component:** Frontend Build System  
**Date:** December 2026

---

## Overview

This document describes the production build configuration for the LAN Dashboard frontend React application using Vite as the build tool.

**Goal:** Generate optimized, minified static assets ready for deployment as part of the Windows installation package.

---

## Build Configuration

### Technology Stack

- **Build Tool:** Vite 6.4.3
- **Framework:** React 19.2.7
- **Language:** TypeScript 5.8.3
- **CSS Framework:** Tailwind CSS 4.3.2
- **Charts:** Recharts 3.11.3
- **Excel Export:** xlsx 0.18.5

### Build Optimizations

The production build includes the following optimizations:

1. **Minification:** esbuild (fast and effective)
2. **Source Maps:** Disabled for production (reduces bundle size)
3. **Code Splitting:** Manual chunks for better caching
4. **Asset Organization:** Organized by type (js/css/images/fonts)
5. **Target:** ES2015 (modern browsers)

### Chunk Splitting Strategy

The build separates code into strategic chunks:

| Chunk | Contents | Purpose |
|-------|----------|---------|
| `vendor-react` | react, react-dom | Core framework (changes rarely) |
| `vendor-charts` | recharts | Large chart library (changes rarely) |
| `vendor-xlsx` | xlsx | Excel export library (changes rarely) |
| `main` | Application code | Changes frequently |

**Benefits:**
- Better browser caching (vendor chunks rarely invalidate)
- Faster subsequent page loads
- Parallel download of chunks

---

## Build Commands

### Development Build

```bash
cd D:\LAN2\frontend
npm run dev
```

Starts development server on `http://localhost:5173` with:
- Hot module replacement (HMR)
- API proxy to backend at `http://localhost:8000`
- Fast rebuilds

### Production Build

```bash
cd D:\LAN2\frontend
npm run build:production
```

Creates optimized production bundle in `dist/` directory.

**Alternative (same result):**
```bash
npm run build
```

### Preview Production Build

```bash
cd D:\LAN2\frontend
npm run preview
```

Serves the production build locally on `http://localhost:4173` for testing before deployment.

---

## Environment Configuration

### Development (.env)

```env
# Not required for development (uses proxy)
```

### Production (.env.production)

```env
# Required: Backend API URL
VITE_API_BASE_URL=https://localhost:8000
```

**Important:** The `VITE_API_BASE_URL` must be set before building for production. This determines where the frontend sends API requests.

### Runtime vs. Build-Time Variables

**Build-time variables** (embedded in JavaScript):
- `VITE_API_BASE_URL` - Backend API endpoint

The frontend uses this URL for all `/api` requests. If the backend runs on a different host or port, update this variable before building.

**Current behavior:**
- Development: Proxies `/api` requests to `http://localhost:8000`
- Production: Uses `VITE_API_BASE_URL` or falls back to relative `/api` paths

---

## Build Output Structure

After running `npm run build`, the `dist/` directory contains:

```
dist/
├── index.html                          # Entry point
├── assets/
│   ├── js/
│   │   ├── main-[hash].js             # Application code
│   │   ├── vendor-react-[hash].js     # React libraries
│   │   ├── vendor-charts-[hash].js    # Chart library
│   │   └── vendor-xlsx-[hash].js      # Excel export
│   ├── css/
│   │   └── main-[hash].css            # Tailwind CSS
│   ├── images/
│   │   └── [name]-[hash].[ext]        # Image assets (if any)
│   └── fonts/
│       └── [name]-[hash].[ext]        # Font files (if any)
```

**Hash naming:** Each file includes a content hash (`[hash]`) for cache busting. When code changes, the hash changes, invalidating browser caches.

---

## Build Size Estimates

Based on current dependencies and code:

| Item | Estimated Size (Uncompressed) | Gzipped |
|------|------------------------------|---------|
| vendor-react | ~150 KB | ~50 KB |
| vendor-charts | ~250 KB | ~80 KB |
| vendor-xlsx | ~400 KB | ~120 KB |
| Application code | ~200 KB | ~60 KB |
| CSS (Tailwind) | ~50 KB | ~10 KB |
| **Total** | **~1.0 MB** | **~320 KB** |

**Notes:**
- Actual sizes depend on code changes
- Vite reports compressed sizes after build
- Modern browsers support gzip/brotli compression
- Initial load downloads all chunks; subsequent loads use cached vendor chunks

---

## Deployment Considerations

### 1. Base Path Configuration

**Current:** `base: '/'` (root of domain)

If deploying to a subdirectory (e.g., `https://example.com/dashboard/`):

```typescript
// vite.config.ts
export default defineConfig({
  base: '/dashboard/',
  // ...
})
```

### 2. Backend API URL

The frontend must know where the backend is:

**Option A: Same origin (recommended)**
- Backend serves both API and frontend
- Frontend uses relative paths (`/api/...`)
- No CORS issues
- Set `VITE_API_BASE_URL=` (empty, uses relative paths)

**Option B: Different origin**
- Backend on different port or host
- Requires CORS configuration on backend
- Set `VITE_API_BASE_URL=https://api.example.com`

**For Windows installation package:** Backend and frontend run on the same machine, so use Option A with `https://localhost:8000`.

### 3. HTTPS Considerations

The backend uses HTTPS with a self-signed certificate:
- Browsers will show security warnings on first visit
- Users must accept the certificate
- Production deployments should use proper certificates

### 4. Static File Serving

The backend FastAPI application should serve the frontend:

```python
# backend/main.py (example)
from fastapi.staticfiles import StaticFiles

app.mount("/", StaticFiles(directory="../frontend/dist", html=True), name="frontend")
```

This configuration:
- Serves `index.html` for all routes (SPA routing)
- Serves static assets from `dist/assets/`
- API routes at `/api/` take precedence

### 5. Browser Caching

The build generates hashed filenames (`main-abc123.js`) which enables:
- **Long cache headers:** Files can be cached indefinitely
- **Automatic invalidation:** Hash changes when content changes
- **index.html:** Should have short cache or no-cache headers

Recommended cache headers:
```
index.html:        no-cache
assets/**/*.js:    max-age=31536000 (1 year)
assets/**/*.css:   max-age=31536000
```

---

## Build Process Integration

### For Phase 10 Installation Package

1. **Build frontend:**
   ```powershell
   cd D:\LAN2\frontend
   
   # Set production API URL
   $env:VITE_API_BASE_URL = "https://localhost:8000"
   
   # Build
   npm run build:production
   ```

2. **Verify output:**
   ```powershell
   dir dist
   # Should show index.html and assets/ directory
   ```

3. **Copy to deployment package:**
   ```powershell
   # Copy entire dist/ directory to package
   Copy-Item -Recurse dist/* ..\deployment-package\frontend\
   ```

4. **Backend serves frontend:**
   - Backend FastAPI mounts `frontend/` as static files
   - Backend serves `index.html` for SPA routing
   - API routes at `/api/` are handled by FastAPI

### Automation Script (PowerShell)

```powershell
# build-frontend.ps1

$ErrorActionPreference = "Stop"

Write-Host "Building LAN Dashboard Frontend..." -ForegroundColor Cyan

# Navigate to frontend directory
Set-Location D:\LAN2\frontend

# Set production environment
$env:VITE_API_BASE_URL = "https://localhost:8000"

# Clean previous build
if (Test-Path dist) {
    Remove-Item -Recurse -Force dist
}

# Install dependencies (if needed)
if (-not (Test-Path node_modules)) {
    Write-Host "Installing dependencies..." -ForegroundColor Yellow
    npm install
}

# Build
Write-Host "Building production bundle..." -ForegroundColor Yellow
npm run build:production

# Verify build
if (-not (Test-Path dist\index.html)) {
    Write-Error "Build failed: dist\index.html not found"
    exit 1
}

# Report size
$distSize = (Get-ChildItem -Recurse dist | Measure-Object -Property Length -Sum).Sum / 1MB
Write-Host "Build complete: $($distSize.ToString('N2')) MB" -ForegroundColor Green

# List output
Write-Host "`nBuild output:" -ForegroundColor Cyan
Get-ChildItem -Recurse dist | Select-Object FullName, Length
```

---

## Troubleshooting

### Build Fails with "out of memory"

**Cause:** Large dependencies or limited Node.js memory

**Solution:**
```bash
# Increase Node.js memory limit
set NODE_OPTIONS=--max-old-space-size=4096
npm run build
```

### "Cannot find module" errors

**Cause:** Missing dependencies

**Solution:**
```bash
npm install
```

### API requests fail in production

**Cause:** Incorrect `VITE_API_BASE_URL`

**Solution:**
1. Check backend is running
2. Verify `VITE_API_BASE_URL` in `.env.production`
3. Rebuild frontend with correct URL
4. Check browser console for CORS errors

### Blank page after deployment

**Cause:** Incorrect base path or missing static file configuration

**Solution:**
1. Check `base` in `vite.config.ts`
2. Verify backend serves frontend correctly
3. Check browser console for 404 errors
4. Verify `index.html` is served for all routes

### CSS not loading

**Cause:** Incorrect asset paths

**Solution:**
1. Check `base` configuration
2. Verify CSS files exist in `dist/assets/css/`
3. Check browser network tab for 404s

---

## Testing Production Build

### Local Testing

1. **Build:**
   ```bash
   npm run build:production
   ```

2. **Preview:**
   ```bash
   npm run preview
   ```

3. **Test in browser:**
   - Open `http://localhost:4173`
   - Check all routes work
   - Verify API calls succeed (requires backend running)
   - Test responsive design
   - Check browser console for errors

### Integration Testing

1. **Backend + Frontend:**
   ```bash
   # Terminal 1: Start backend
   cd D:\LAN2\backend
   python -m app.main
   
   # Terminal 2: Preview frontend
   cd D:\LAN2\frontend
   npm run preview
   ```

2. **Full system test:**
   - Login functionality
   - All reports load
   - Charts render
   - Excel exports work
   - Navigation between routes
   - API error handling

---

## Optimization Checklist

Before finalizing the build:

- [ ] `sourcemap: false` in `vite.config.ts`
- [ ] `VITE_API_BASE_URL` set correctly
- [ ] Dependencies up to date (`npm update`)
- [ ] No console errors in preview mode
- [ ] Bundle size under 2 MB uncompressed
- [ ] Chunk splitting working (3 vendor chunks + main)
- [ ] All routes accessible
- [ ] API requests succeed
- [ ] Charts render correctly
- [ ] Excel exports work
- [ ] Mobile responsive (test at 375px width)
- [ ] Print layouts work

---

## Performance Monitoring

### Build Metrics

Vite reports build metrics:

```
vite v6.4.3 building for production...
✓ 245 modules transformed.
dist/index.html                    0.52 kB │ gzip:  0.31 kB
dist/assets/vendor-react-abc123.js   152.34 kB │ gzip:  49.21 kB
dist/assets/vendor-charts-def456.js  248.73 kB │ gzip:  78.92 kB
dist/assets/vendor-xlsx-ghi789.js    395.28 kB │ gzip: 118.44 kB
dist/assets/main-jkl012.js           187.65 kB │ gzip:  58.33 kB
dist/assets/main-mno345.css           45.21 kB │ gzip:   9.87 kB
✓ built in 4.23s
```

**Watch for:**
- Total size > 2 MB uncompressed (investigate large dependencies)
- Build time > 30s (indicates potential issues)
- Chunk size warnings (Vite warns at 500 KB)

### Runtime Performance

After deployment, monitor:
- Initial page load time (should be < 3s on 3G)
- Time to interactive (< 5s)
- Lighthouse score (aim for 90+ on Performance)

---

## References

- **Vite Documentation:** https://vitejs.dev/guide/build.html
- **React Production Build:** https://react.dev/learn/start-a-new-react-project
- **Deployment Guide:** `docs/INSTALLATION_GUIDE.md` (Phase 10)

---

**Last Updated:** December 2026  
**Status:** Production-ready configuration
