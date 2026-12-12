# Frontend Environment Variables

**Phase:** 10 - Installation & Packaging  
**Component:** Frontend Configuration  
**Date:** December 2026

---

## Overview

The LAN Dashboard frontend uses environment variables for build-time configuration. These variables are embedded into the JavaScript bundle during the build process and cannot be changed after building.

---

## Environment Files

### Location

```
frontend/
├── .env.production          # Production environment template
└── .env.development         # Development environment (optional)
```

### File Format

```env
# Lines starting with # are comments
VITE_API_BASE_URL=https://localhost:8000
```

---

## Available Variables

### VITE_API_BASE_URL

**Purpose:** Backend API endpoint for all `/api` requests

**Type:** String (URL)

**Required:** Yes (for production builds)

**Default:** Empty (uses relative paths)

**Examples:**

```env
# Same machine (recommended for Windows installation)
VITE_API_BASE_URL=https://localhost:8000

# Different port
VITE_API_BASE_URL=https://localhost:9000

# Different host
VITE_API_BASE_URL=https://api.example.com

# Relative paths (empty value)
VITE_API_BASE_URL=
```

**Usage in code:**

```typescript
// frontend/src/api/client.ts
const API_BASE = import.meta.env.VITE_API_BASE_URL || '';
const response = await fetch(`${API_BASE}/api/health`);
```

---

## Configuration by Deployment Scenario

### Scenario 1: Windows Installation Package (Default)

**Backend:** `https://localhost:8000`  
**Frontend:** Served by backend at `https://localhost:8000/`

**.env.production:**
```env
VITE_API_BASE_URL=https://localhost:8000
```

**Note:** Backend and frontend on same origin, no CORS needed.

### Scenario 2: Separate Frontend/Backend Servers

**Backend:** `https://api.example.com`  
**Frontend:** `https://dashboard.example.com`

**.env.production:**
```env
VITE_API_BASE_URL=https://api.example.com
```

**Note:** Requires CORS configuration on backend.

### Scenario 3: Subdirectory Deployment

**Backend:** `https://example.com/api`  
**Frontend:** `https://example.com/dashboard/`

**.env.production:**
```env
VITE_API_BASE_URL=https://example.com
```

**vite.config.ts:**
```typescript
export default defineConfig({
  base: '/dashboard/',
  // ...
})
```

---

## Setting Environment Variables

### Method 1: .env.production File (Recommended)

1. Navigate to frontend directory:
   ```powershell
   cd D:\LAN2\frontend
   ```

2. Edit `.env.production`:
   ```powershell
   notepad .env.production
   ```

3. Set the variable:
   ```env
   VITE_API_BASE_URL=https://localhost:8000
   ```

4. Build:
   ```powershell
   npm run build:production
   ```

### Method 2: Command Line (Temporary)

**PowerShell:**
```powershell
$env:VITE_API_BASE_URL = "https://localhost:8000"
npm run build:production
```

**Bash/Git Bash:**
```bash
export VITE_API_BASE_URL=https://localhost:8000
npm run build:production
```

**Note:** Environment variable is only set for current terminal session.

### Method 3: Build Script (Automated)

```powershell
# build-frontend.ps1
param(
    [string]$ApiBaseUrl = "https://localhost:8000"
)

$env:VITE_API_BASE_URL = $ApiBaseUrl
npm run build:production
```

Usage:
```powershell
.\build-frontend.ps1 -ApiBaseUrl "https://localhost:8000"
```

---

## Validation

### Check Current Configuration

**During build:**
Vite shows environment variables that start with `VITE_`:

```
VITE v6.4.3  ready in 234 ms

➜  Local:   http://localhost:5173/
➜  Network: use --host to expose

VITE_API_BASE_URL: https://localhost:8000
```

**After build:**
Inspect `dist/assets/main-[hash].js` and search for the URL:

```powershell
# PowerShell
Select-String -Path "dist/assets/main-*.js" -Pattern "localhost:8000"
```

Should find the configured URL embedded in the bundle.

**At runtime:**
Open browser console and check API requests:
1. Open browser DevTools (F12)
2. Go to Network tab
3. Navigate in the application
4. Check API request URLs (should use configured base URL)

---

## Troubleshooting

### Variable Not Working

**Symptom:** API requests go to wrong URL

**Causes:**
1. Variable not prefixed with `VITE_`
2. Set after build (variables are build-time, not runtime)
3. Typo in variable name

**Solution:**
1. Ensure variable name is exactly `VITE_API_BASE_URL`
2. Rebuild after changing variable
3. Clear browser cache

### Empty/Undefined Variable

**Symptom:** API requests fail with relative paths

**Cause:** Variable not set before build

**Solution:**
1. Set variable in `.env.production`
2. Or set via command line before build
3. Rebuild

### CORS Errors

**Symptom:** Browser console shows CORS policy errors

**Cause:** Frontend and backend on different origins without CORS configuration

**Solutions:**

**Option A:** Same origin (recommended)
- Configure backend to serve frontend
- Use relative paths or same domain
- Set `VITE_API_BASE_URL=` (empty)

**Option B:** Configure CORS on backend
```python
# backend/main.py
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://dashboard.example.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

## Security Considerations

### What NOT to Put in Environment Variables

**Never include:**
- Passwords or API keys
- Database credentials
- Secret tokens
- Private keys
- User data

**Why:** Environment variables are embedded in JavaScript and visible to anyone who downloads the frontend code.

### Safe to Include

**Public configuration:**
- API endpoint URLs
- Feature flags (if public)
- Application version
- Public service URLs

### Sensitive Configuration

For sensitive backend configuration, use:
- Backend environment variables
- Configuration files (not checked into git)
- Secure credential storage (Windows DPAPI)

**Frontend should never contain secrets.**

---

## Phase 10 Integration

### Installation Package Requirements

The Windows installation package must:

1. **Build frontend with correct URL:**
   ```powershell
   # During package creation
   cd frontend
   $env:VITE_API_BASE_URL = "https://localhost:8000"
   npm run build:production
   ```

2. **Include built frontend:**
   ```
   deployment-package/
   ├── backend/
   │   └── lan-dashboard-backend.exe
   └── frontend/
       └── dist/
           ├── index.html
           └── assets/
   ```

3. **Backend serves frontend:**
   Backend FastAPI mounts `frontend/dist/` as static files.

### Post-Installation Configuration

**If backend URL changes after installation:**

1. Must rebuild frontend with new URL
2. Or use reverse proxy to maintain URL
3. Or configure backend to serve at original URL

**Recommendation:** Keep backend at `https://localhost:8000` for consistency.

---

## Development vs. Production

### Development Mode

**Run:** `npm run dev`

**Behavior:**
- Vite dev server on port 5173
- Proxies `/api` requests to `http://localhost:8000`
- Hot module replacement (HMR)
- Not optimized

**Environment:** `.env` or `.env.development` (optional)

### Production Mode

**Build:** `npm run build:production`

**Behavior:**
- Generates static files in `dist/`
- Minified and optimized
- Uses `VITE_API_BASE_URL` from `.env.production`
- No HMR

**Environment:** `.env.production` (required)

---

## Quick Reference

| Task | Command |
|------|---------|
| Set production URL | Edit `.env.production` |
| Build with production env | `npm run build:production` |
| Build with custom URL | `$env:VITE_API_BASE_URL="https://..."; npm run build` |
| Check built bundle | `Select-String -Path "dist/assets/main-*.js" -Pattern "localhost"` |
| Test production build | `npm run preview` |

---

## References

- **Vite Environment Variables:** https://vitejs.dev/guide/env-and-mode.html
- **Frontend Build Guide:** `docs/phase_10/FRONTEND_BUILD.md`
- **Backend Configuration:** `docs/phase_10/BACKEND_CONFIG.md` (TBD)

---

**Last Updated:** December 2026  
**Status:** Production-ready
