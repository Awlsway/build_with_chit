# Build Frontend for Production
# Phase 10 - Installation & Packaging
# This script builds the frontend with production configuration

param(
    [Parameter(Mandatory=$false)]
    [string]$ApiBaseUrl = "https://localhost:8000",

    [Parameter(Mandatory=$false)]
    [switch]$Clean = $false,

    [Parameter(Mandatory=$false)]
    [switch]$SkipInstall = $false
)

$ErrorActionPreference = "Stop"

# Script configuration
$FrontendDir = "D:\LAN2\frontend"
$DistDir = Join-Path $FrontendDir "dist"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "LAN Dashboard - Frontend Production Build" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Navigate to frontend directory
if (-not (Test-Path $FrontendDir)) {
    Write-Error "Frontend directory not found: $FrontendDir"
    exit 1
}

Set-Location $FrontendDir
Write-Host "Working directory: $FrontendDir" -ForegroundColor Gray
Write-Host ""

# Clean previous build if requested
if ($Clean -and (Test-Path $DistDir)) {
    Write-Host "Cleaning previous build..." -ForegroundColor Yellow
    Remove-Item -Recurse -Force $DistDir
    Write-Host "✓ Cleaned dist/ directory" -ForegroundColor Green
    Write-Host ""
}

# Check for package.json
if (-not (Test-Path "package.json")) {
    Write-Error "package.json not found in $FrontendDir"
    exit 1
}

# Install dependencies if needed
if (-not $SkipInstall) {
    if (-not (Test-Path "node_modules")) {
        Write-Host "Installing dependencies..." -ForegroundColor Yellow
        npm install
        if ($LASTEXITCODE -ne 0) {
            Write-Error "npm install failed"
            exit 1
        }
        Write-Host "✓ Dependencies installed" -ForegroundColor Green
        Write-Host ""
    } else {
        Write-Host "✓ Dependencies already installed (use -Clean to reinstall)" -ForegroundColor Gray
        Write-Host ""
    }
}

# Set production environment variable
Write-Host "Configuration:" -ForegroundColor Cyan
Write-Host "  API Base URL: $ApiBaseUrl" -ForegroundColor Gray
$env:VITE_API_BASE_URL = $ApiBaseUrl
Write-Host ""

# Build
Write-Host "Building production bundle..." -ForegroundColor Yellow
Write-Host "  Command: npm run build:production" -ForegroundColor Gray
Write-Host ""

$buildStart = Get-Date
npm run build:production
$buildEnd = Get-Date
$buildDuration = ($buildEnd - $buildStart).TotalSeconds

if ($LASTEXITCODE -ne 0) {
    Write-Error "Build failed"
    exit 1
}

Write-Host ""
Write-Host "✓ Build completed in $($buildDuration.ToString('N2')) seconds" -ForegroundColor Green
Write-Host ""

# Verify build output
Write-Host "Verifying build output..." -ForegroundColor Yellow

if (-not (Test-Path $DistDir)) {
    Write-Error "Build output directory not found: $DistDir"
    exit 1
}

if (-not (Test-Path (Join-Path $DistDir "index.html"))) {
    Write-Error "index.html not found in build output"
    exit 1
}

$assetsDir = Join-Path $DistDir "assets"
if (-not (Test-Path $assetsDir)) {
    Write-Error "assets/ directory not found in build output"
    exit 1
}

Write-Host "✓ Build output verified" -ForegroundColor Green
Write-Host ""

# Calculate build size
Write-Host "Build Statistics:" -ForegroundColor Cyan
$distSize = (Get-ChildItem -Recurse $DistDir | Measure-Object -Property Length -Sum).Sum
$distSizeMB = $distSize / 1MB

Write-Host "  Total size: $($distSizeMB.ToString('N2')) MB ($($distSize.ToString('N0')) bytes)" -ForegroundColor Gray

# Count files by type
$jsFiles = Get-ChildItem -Recurse $DistDir -Filter "*.js" | Measure-Object -Property Length -Sum
$cssFiles = Get-ChildItem -Recurse $DistDir -Filter "*.css" | Measure-Object -Property Length -Sum
$htmlFiles = Get-ChildItem -Recurse $DistDir -Filter "*.html" | Measure-Object -Property Length -Sum

Write-Host "  JavaScript: $($jsFiles.Count) files, $(($jsFiles.Sum / 1KB).ToString('N2')) KB" -ForegroundColor Gray
Write-Host "  CSS: $($cssFiles.Count) files, $(($cssFiles.Sum / 1KB).ToString('N2')) KB" -ForegroundColor Gray
Write-Host "  HTML: $($htmlFiles.Count) files, $(($htmlFiles.Sum / 1KB).ToString('N2')) KB" -ForegroundColor Gray
Write-Host ""

# List output structure
Write-Host "Build Output Structure:" -ForegroundColor Cyan
Write-Host "  dist/" -ForegroundColor Gray
Write-Host "  ├── index.html" -ForegroundColor Gray
Write-Host "  └── assets/" -ForegroundColor Gray

$assetDirs = Get-ChildItem $assetsDir -Directory
foreach ($dir in $assetDirs) {
    $fileCount = (Get-ChildItem $dir.FullName -File).Count
    Write-Host "      ├── $($dir.Name)/ ($fileCount files)" -ForegroundColor Gray
}

$assetFiles = Get-ChildItem $assetsDir -File
if ($assetFiles.Count -gt 0) {
    Write-Host "      └── $($assetFiles.Count) files" -ForegroundColor Gray
}

Write-Host ""

# Check for vendor chunks
Write-Host "Chunk Splitting:" -ForegroundColor Cyan
$jsDir = Join-Path $assetsDir "js"
if (Test-Path $jsDir) {
    $vendorReact = Get-ChildItem $jsDir -Filter "vendor-react-*.js"
    $vendorCharts = Get-ChildItem $jsDir -Filter "vendor-charts-*.js"
    $vendorXlsx = Get-ChildItem $jsDir -Filter "vendor-xlsx-*.js"
    $mainChunk = Get-ChildItem $jsDir -Filter "main-*.js"

    if ($vendorReact) {
        Write-Host "  ✓ vendor-react chunk: $(($vendorReact.Length / 1KB).ToString('N2')) KB" -ForegroundColor Green
    } else {
        Write-Host "  ⚠ vendor-react chunk not found" -ForegroundColor Yellow
    }

    if ($vendorCharts) {
        Write-Host "  ✓ vendor-charts chunk: $(($vendorCharts.Length / 1KB).ToString('N2')) KB" -ForegroundColor Green
    } else {
        Write-Host "  ⚠ vendor-charts chunk not found" -ForegroundColor Yellow
    }

    if ($vendorXlsx) {
        Write-Host "  ✓ vendor-xlsx chunk: $(($vendorXlsx.Length / 1KB).ToString('N2')) KB" -ForegroundColor Green
    } else {
        Write-Host "  ⚠ vendor-xlsx chunk not found" -ForegroundColor Yellow
    }

    if ($mainChunk) {
        Write-Host "  ✓ main chunk: $(($mainChunk.Length / 1KB).ToString('N2')) KB" -ForegroundColor Green
    }
} else {
    Write-Host "  ⚠ No js/ directory found (chunks may be in assets/)" -ForegroundColor Yellow
}

Write-Host ""

# Success summary
Write-Host "========================================" -ForegroundColor Green
Write-Host "Build Successful!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "  1. Test the build locally:" -ForegroundColor Gray
Write-Host "     npm run preview" -ForegroundColor White
Write-Host ""
Write-Host "  2. Copy to deployment package:" -ForegroundColor Gray
Write-Host "     Copy-Item -Recurse dist\* ..\deployment-package\frontend\" -ForegroundColor White
Write-Host ""
Write-Host "  3. Configure backend to serve frontend" -ForegroundColor Gray
Write-Host ""
Write-Host "Build output location: $DistDir" -ForegroundColor Gray
Write-Host ""

exit 0
