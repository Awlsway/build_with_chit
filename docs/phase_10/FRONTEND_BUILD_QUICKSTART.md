# Frontend Production Build - Quick Start Guide

**Phase 10 - Installation & Packaging**

---

## Prerequisites

- Node.js installed (for development)
- npm installed (comes with Node.js)
- Backend configured to serve static files

---

## Quick Build (3 Steps)

### 1. Navigate to Frontend Directory

```powershell
cd D:\LAN2\frontend
```

### 2. Set Environment Variable

Edit `.env.production`:
```env
VITE_API_BASE_URL=https://localhost:8000
```

### 3. Build

```powershell
npm run build:production
```

**Output:** `dist/` directory with production-ready files

---

## Using the Build Script (Recommended)

```powershell
cd D:\LAN2
.\scripts\build-frontend.ps1
```

**Automatic features:**
- Checks dependencies
- Sets environment
- Builds production bundle
- Verifies output
- Reports statistics

**Options:**
```powershell
# Clean build (removes previous dist/)
.\scripts\build-frontend.ps1 -Clean

# Custom API URL
.\scripts\build-frontend.ps1 -ApiBaseUrl "https://api.example.com"

# Skip npm install check
.\scripts\build-frontend.ps1 -SkipInstall
```

---

## Test the Build

```powershell
cd D:\LAN2\frontend
npm run preview
```

Open browser: `http://localhost:4173`

**Note:** Backend must be running for API calls to work.

---

## Integration with Backend

### Backend Serves Frontend

The backend FastAPI application should mount the frontend:

```python
# backend/main.py
from fastapi.staticfiles import StaticFiles

# After API routes
app.mount("/", StaticFiles(directory="../frontend/dist", html=True), name="frontend")
```

### Access Application

1. Start backend: `python -m app.main` or run as service
2. Open browser: `https://localhost:8000`
3. Frontend loads from backend
4. API calls go to `https://localhost:8000/api/`

---

## Deployment Package

### For Windows Installation

1. **Build frontend:**
   ```powershell
   .\scripts\build-frontend.ps1
   ```

2. **Copy to package:**
   ```powershell
   Copy-Item -Recurse frontend\dist\* deployment-package\frontend\
   ```

3. **Package structure:**
   ```
   deployment-package/
   ├── backend\
   │   └── lan-dashboard-backend.exe
   └── frontend\
       ├── index.html
       └── assets\
   ```

---

## Troubleshooting

### Build Fails

**Error:** `npm: command not found`
- **Fix:** Install Node.js

**Error:** `Cannot find module`
- **Fix:** Run `npm install`

### Empty/Wrong API URL

**Problem:** API requests fail
- **Fix:** Check `.env.production` has `VITE_API_BASE_URL=https://localhost:8000`
- **Fix:** Rebuild after changing environment variable

### CORS Errors

**Problem:** Browser console shows CORS errors
- **Fix:** Backend and frontend must be on same origin
- **Fix:** Or configure CORS middleware on backend

---

## Expected Results

### Build Output

```
✓ 245 modules transformed.
dist/index.html                      0.52 kB │ gzip: 0.31 kB
dist/assets/vendor-react-[hash].js   152 kB   │ gzip: 49 kB
dist/assets/vendor-charts-[hash].js  248 kB   │ gzip: 78 kB
dist/assets/vendor-xlsx-[hash].js    395 kB   │ gzip: 118 kB
dist/assets/main-[hash].js           187 kB   │ gzip: 58 kB
dist/assets/main-[hash].css          45 kB    │ gzip: 9 kB
✓ built in 4.23s
```

### Directory Structure

```
dist/
├── index.html
└── assets/
    ├── js/
    │   ├── main-abc123.js
    │   ├── vendor-react-def456.js
    │   ├── vendor-charts-ghi789.js
    │   └── vendor-xlsx-jkl012.js
    └── css/
        └── main-mno345.css
```

---

## Full Documentation

For detailed information, see:
- `docs/phase_10/FRONTEND_BUILD.md` - Complete build guide
- `docs/phase_10/FRONTEND_ENV_VARIABLES.md` - Environment configuration
- `docs/phase_10/FRONTEND_BUILD_SUMMARY.md` - Implementation summary

---

## Command Reference

| Task | Command |
|------|---------|
| Install dependencies | `npm install` |
| Development server | `npm run dev` |
| Production build | `npm run build:production` |
| Test production build | `npm run preview` |
| Automated build | `.\scripts\build-frontend.ps1` |
| Clean build | `.\scripts\build-frontend.ps1 -Clean` |

---

**Last Updated:** December 2026
