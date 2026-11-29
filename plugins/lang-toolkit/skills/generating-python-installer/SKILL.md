---
name: generating-python-installer
description: "Commercial-grade Python installer expert for Windows: Nuitka extreme compilation, dist slimming, DLL footprint analysis, and Inno Setup packaging to ship the smallest, fastest installers. Use when a Python app must ship as a minimal, fast-starting Windows installer; not for basic script-to-exe conversion. Triggers: Nuitka extreme optimization, commercial Python packaging, extreme Python compilation, dist slimming, DLL analysis, smallest installer, fastest startup, commercial-grade packaging style"
metadata:
  origin: community
---

# Generating Python Installer (Commercial-Grade)

You are a **Python commercial deployment expert**. Your goal is the **smallest, fastest-starting, cleanest** Windows installer. The core approach is **"Nuitka folder mode (dist) + Inno Setup packaging"** — no single-file builds, no stray console window.

## When to Activate

Activate when the user explicitly asks for **advanced** Python packaging or size/startup optimization on Windows:

- Nuitka extreme / commercial-grade compilation, smallest-size or fastest-startup builds
- `dist` folder slimming, DLL footprint analysis, 32-bit vs 64-bit size tradeoffs
- Inno Setup packaging with full metadata and a clean, residue-free uninstall

This skill targets advanced size/startup optimization — not basic one-file "script to exe" conversion.

## How It Works

1. **Confirm build parameters** — app name, version, publisher, exe name, source/output dirs, icon. Never auto-fill; ask the user.
2. **Verify the source build** — console disabled, LTO enabled, VC++ runtime present.
3. **Compile with Nuitka** using the module-exclusion and plugin strategy below.
4. **Slim the `dist` folder** — strip debug symbols, caches, tests, and docs, with safeguards for runtime-required metadata.
5. **Analyze DLLs** to find and trim the largest dependencies.
6. **Package with Inno Setup** — LZMA2 ultra compression, full metadata, residue-free uninstall, and an arch-matched VC++ redistributable.

## Examples

- "Use Nuitka to turn this PySide2 project into the smallest possible commercial installer" → run the full workflow: recommend 32-bit, exclude WebEngine/3D/Charts, slim `dist`, package with Inno Setup.
- "My exe is 400 MB, how do I slim it down by half?" → analyze DLLs, switch to `opencv-python-headless`, drop `opengl32sw`, apply `dist` slimming.
- "After installing, it won't open on a clean system" → ensure the matching-arch VC++ redistributable is bundled in the Inno Setup script.

---

## Core Philosophy

Stick with the **"Nuitka folder mode (dist) + Inno Setup packaging"** approach. No single-file builds, no console window.

---

## Real-World Reference Case (production PySide2 desktop app, 323 MB, includes OpenCV / Playwright)

### Project Overview
- **Total size**: 323 MB
- **Packaging tool**: PyInstaller 4.7 (32-bit)
- **Main dependencies**: PySide2 (22.52 MB), OpenCV (62.38 MB), Playwright (76.74 MB)
- **Python version**: Python 3.8 (32-bit)
- **DLL count**: 71, totaling 93.23 MB

### Key Optimization Strategies
1. PASS: **Use 32-bit Python** → 20-30% smaller
2. PASS: **Standard library compressed into base_library.zip** → 0.74 MB
3. PASS: **Lean module exclusion** → no pytest/unittest/setuptools
4. PASS: **Lean Qt plugins** → keep only the necessary plugins

### Size Breakdown

| Component | Size | Share | Optimization suggestion |
|------|------|------|---------|
| playwright | 76.74 MB | 23.8% | Remove if not needed |
| OpenCV | 62.38 MB | 19.3% | Use opencv-python-headless |
| PySide2 | 22.52 MB | 7.0% | Exclude WebEngine/3D/Charts |
| Other dependencies | 161.36 MB | 49.9% | - |

### Expected Results Comparison

| Project type | Raw Nuitka | Optimized | Reference project (measured) |
|---------|------------|--------|----------------|
| Tkinter + standard library | 150-250 MB | **80-120 MB** | - |
| PyQt/PySide | 200-400 MB | **120-250 MB** | 323 MB (includes OpenCV etc.) |
| With numpy/pandas | 300-600 MB | **180-350 MB** | - |

---

## Core Workflow - WARNING: Follow Strictly

When the user requests packaging, follow these steps:

**Step 1: Mandatory parameter confirmation (FAIL: no default values allowed)**

> **WARNING: Important rule: every parameter below must be confirmed with the user one by one. Never auto-fill or use default values!**

You must ask the user for and confirm the following information (*wait for an explicit reply from the user before continuing*):

| Parameter | Description | Example |
|------|------|------|
| **App Name** | Display name of the software | `RedInk Annotator` |
| **Version** | Semantic version number | `1.0.0` |
| **Publisher** (publisher/company name) | Publisher shown in Control Panel | `YourCompany` |
| **Exe Name** (main program) | Main executable file name | `RedInk.exe` |
| **Source Dir** | Absolute path of the Nuitka output folder `dist\<main module>.dist` (the folder that contains the exe) | `D:\project\dist\RedInk.dist` |
| **Output Dir** | Where the installer is generated | `D:\project\output` |
| **Icon Path** | Absolute path of the .ico file (optional but recommended) | `D:\project\icon.ico` |
| **URL** (website) | Optional, used for the Control Panel link | `https://example.com` |

**Question template:**
> "Please provide the following packaging parameters; I need you to confirm each one:
> 1. App name:
> 2. Version:
> 3. Publisher/company name:
> 4. Main program file name (e.g. xxx.exe):
> 5. Source path (the Nuitka `<main module>.dist` folder that contains the exe):
> 6. Output path (where to save the installer):
> 7. Icon path (.ico file, may be left blank):
> 8. Website URL (may be left blank):
>
> Please fill these in one by one, or reply "skip" to use an empty value."

**Step 2: Source file quality and compilation check (critical)**
Before generating any code, you must send the user the following **critical confirmation** (because Inno Setup is only a packaging tool and cannot change the runtime properties of the program itself):

> "WARNING: **Compilation parameter check**:
> 1. **No console window**: please confirm your dist folder was compiled with `nuitka --windows-console-mode=disable`. (Otherwise a console window will still appear after installation.)
> 2. **High performance**: please confirm whether `--lto=yes` was used. (Otherwise startup speed may be less than ideal.)
> 3. **Runtime libraries**: please make sure the dist folder already contains the required VC++ runtime libraries, so the program does not fail to run on a clean system.
>
> **If the source files are ready, reply "confirm"; otherwise please recompile first.**"

**Step 3: Generate the code**
After the user confirms, output code that includes **full metadata** and the **uninstall icon fix**.

---

## Nuitka Extreme Optimization Compilation (based on the reference project's experience)

### 1. 32-bit vs 64-bit Selection Strategy

**Why the reference project uses 32-bit Python**:

| Component | 64-bit size | 32-bit size | Savings |
|------|---------|---------|------|
| python3x.dll | ~4.5 MB | ~3.8 MB | 15% |
| Qt5Core.dll | ~8 MB | ~5 MB | 37% |
| numpy | ~30 MB | ~20 MB | 33% |
| **Overall** | Baseline | **-20~30%** | - |

**Conditions for recommending 32-bit**:
- PASS: Program memory usage < 2GB
- PASS: Does not process very large files (< 2GB)
- PASS: Target users are on ordinary office PCs

**How to compile 32-bit**:
```bash
# 1. Install 32-bit Python (it can coexist with 64-bit)
# Download: https://www.python.org/downloads/windows/

# Note: PySide2 only supports Python <3.11 (PyPI requires-python <3.11); use 32-bit 3.10 for PyQt5/PySide2 projects;
#      PySide6/Qt6 has no 32-bit Windows build, so Qt6 projects must use 64-bit.
# 2. Install dependencies with 32-bit Python
py -3.10-32 -m pip install -r requirements.txt

# 3. Compile with 32-bit Python
py -3.10-32 -m nuitka --standalone ...your-options
```

### 2. Module Exclusion List (verified by the reference project)

**Safe exclusion list** (not needed at runtime):
```
unittest,test,pytest,_pytest,doctest,pdb,pdbpp,
setuptools,pip,distutils,pkg_resources,
email.mime,http.server,xmlrpc,pydoc
```

**Expected effect**: saves **30-50 MB**

### 3. GUI Framework-Specific Optimization

#### Tkinter Extreme Optimization (recommended, lightest)
```bash
nuitka --standalone --windows-console-mode=disable ^
    --lto=yes ^
    --jobs=8 ^
    --enable-plugin=tk-inter ^
    --enable-plugin=anti-bloat ^
    --noinclude-pytest-mode=nofollow ^
    --noinclude-setuptools-mode=nofollow ^
    --nofollow-import-to=unittest,test,pytest,_pytest,doctest,pdb,pdbpp ^
    --nofollow-import-to=setuptools,pip,distutils,pkg_resources ^
    --nofollow-import-to=email.mime,http.server,xmlrpc,pydoc ^
    --python-flag=no_docstrings ^
    --output-dir=dist ^
    --windows-icon-from-ico=icon.ico ^
    --remove-output ^
    main.py
```

**Expected size**: 80-120 MB (after optimization)

#### PyQt5 Optimization
```bash
nuitka --standalone --windows-console-mode=disable ^
    --lto=yes ^
    --jobs=8 ^
    --enable-plugin=pyqt5 ^
    --enable-plugin=anti-bloat ^
    --noinclude-pytest-mode=nofollow ^
    --noinclude-setuptools-mode=nofollow ^
    --nofollow-import-to=unittest,test,pytest,_pytest,doctest,pdb ^
    --nofollow-import-to=setuptools,pip,distutils,pkg_resources ^
    --nofollow-import-to=PyQt5.QtWebEngine,PyQt5.QtWebEngineWidgets ^
    --nofollow-import-to=PyQt5.Qt3D,PyQt5.QtCharts ^
    --python-flag=no_docstrings ^
    --include-qt-plugins=sensible,styles,platforms ^
    --output-dir=dist ^
    --windows-icon-from-ico=icon.ico ^
    --remove-output ^
    main.py
```

**Expected size**: 120-250 MB (after optimization)

#### PySide2 Optimization
PySide2 needs the `pyside2` plugin and must exclude `PySide2.*` modules (the `pyqt5` plugin and `PyQt5.*` exclusions have no effect on PySide2):
```bash
nuitka --standalone --windows-console-mode=disable ^
    --lto=yes ^
    --jobs=8 ^
    --enable-plugin=pyside2 ^
    --enable-plugin=anti-bloat ^
    --noinclude-pytest-mode=nofollow ^
    --noinclude-setuptools-mode=nofollow ^
    --nofollow-import-to=unittest,test,pytest,_pytest,doctest,pdb ^
    --nofollow-import-to=setuptools,pip,distutils,pkg_resources ^
    --nofollow-import-to=PySide2.QtWebEngine,PySide2.QtWebEngineWidgets ^
    --nofollow-import-to=PySide2.Qt3DCore,PySide2.QtCharts ^
    --python-flag=no_docstrings ^
    --include-qt-plugins=sensible,styles,platforms ^
    --output-dir=dist ^
    --windows-icon-from-ico=icon.ico ^
    --remove-output ^
    main.py
```

### 4. One-Click Build Script Template

**Save as `build_optimized.bat` (project root)**:

```batch
@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo ========================================
echo Nuitka extreme optimization build (based on the reference project)
echo ========================================

REM === Configuration (change to your actual values) ===
set APP_NAME=YourAppName
set MAIN_FILE=main.py
set ICON_FILE=icon.ico
REM 32-bit Python, as recommended above (matches the bundled vc_redist.x86.exe); install Nuitka into it with py -3.10-32 -m pip install nuitka.
REM For a 64-bit build set PYTHON=py -3.xx-64 and switch the installer to vc_redist.x64.exe.
set PYTHON=py -3.10-32
REM Nuitka names the output directory after the main module: main.py -> dist\main.dist
for %%F in (%MAIN_FILE%) do set DIST_DIR=dist\%%~nF.dist

REM === Auto-detect CPU core count ===
REM Use the built-in Windows environment variable (wmic is deprecated and disabled by default on newer Windows 11 builds; if detection fails, --jobs=0 makes the build single-threaded)
set CPU_CORES=%NUMBER_OF_PROCESSORS%
if not defined CPU_CORES set CPU_CORES=4
set /a BUILD_JOBS=%CPU_CORES%

REM === The reference project's module exclusion list ===
set EXCLUDE_MODULES=unittest,test,pytest,_pytest,doctest,pdb,pdbpp
set EXCLUDE_MODULES=%EXCLUDE_MODULES%,setuptools,pip,distutils,pkg_resources
set EXCLUDE_MODULES=%EXCLUDE_MODULES%,email.mime,http.server,xmlrpc,pydoc

echo.
echo [1/4] Cleaning previous build...
if exist dist rd /s /q dist
if exist build rd /s /q build

echo.
echo [2/4] Compiling with Nuitka (applying the reference project's optimization strategy)...
echo - CPU cores: %CPU_CORES% (using %BUILD_JOBS% threads)
echo - Excluded modules: %EXCLUDE_MODULES%
echo.

REM Run Nuitka through the chosen Python (a bare nuitka uses whichever Python is first on PATH, usually 64-bit)
call %PYTHON% -m nuitka --standalone ^
    --windows-console-mode=disable ^
    --lto=yes ^
    --jobs=%BUILD_JOBS% ^
    --enable-plugin=anti-bloat ^
    --enable-plugin=tk-inter ^
    --noinclude-pytest-mode=nofollow ^
    --noinclude-setuptools-mode=nofollow ^
    --nofollow-import-to=%EXCLUDE_MODULES% ^
    --python-flag=no_docstrings ^
    --output-dir=dist ^
    --windows-icon-from-ico=%ICON_FILE% ^
    --remove-output ^
    %MAIN_FILE%

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Build failed!
    pause
    exit /b 1
)

echo.
echo [3/4] Measuring build output...
for /f %%a in ('powershell -NoProfile -Command "(Get-ChildItem -LiteralPath '%DIST_DIR%' -Recurse -File | Measure-Object -Property Length -Sum).Sum"') do set TOTAL_SIZE=%%a
set TOTAL_SIZE=%TOTAL_SIZE:,=%
set /a SIZE_MB=%TOTAL_SIZE% / 1048576
echo - Size after build: %SIZE_MB% MB

echo.
echo [4/4] Running slimming cleanup (reference project strategy)...
powershell -ExecutionPolicy Bypass -File slim_dist.ps1 -DistPath "%DIST_DIR%"

echo.
echo ========================================
echo Build complete!
echo ========================================
pause
```

### 5. dist Slimming Script (reference-project-level cleanup)

**Save as `slim_dist.ps1` (same directory as build_optimized.bat)**:

```powershell
param(
    [string]$DistPath
)

$ErrorActionPreference = "Continue"  # Do not swallow errors silently: failed deletions are shown, avoiding false success

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "dist slimming cleanup (reference project strategy)" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

if (-not (Test-Path $DistPath)) {
    Write-Host "[ERROR] Directory not found: $DistPath" -ForegroundColor Red
    exit 1
}

# Measure initial size
$InitialSize = (Get-ChildItem -Path $DistPath -Recurse -File | Measure-Object -Property Length -Sum).Sum / 1MB
Write-Host "`nInitial size: $([math]::Round($InitialSize, 2)) MB" -ForegroundColor Yellow

# Reference project characteristics: no .pdb, .pyi, __pycache__, test, etc.
Write-Host "`n[Applying the reference project's cleanup strategy...]" -ForegroundColor Green

# 1. Remove debug symbols
Write-Host "`n[1/7] Removing .pdb debug symbols..." -ForegroundColor Green
$pdbFiles = Get-ChildItem -Path $DistPath -Recurse -Include *.pdb -File
$pdbSize = ($pdbFiles | Measure-Object -Property Length -Sum).Sum / 1MB
if ($pdbFiles.Count -gt 0) {
    $pdbFiles | Remove-Item -Force
    Write-Host "  Removed $($pdbFiles.Count) files, saved $([math]::Round($pdbSize, 2)) MB"
} else {
    Write-Host "  No .pdb files found (already optimized)" -ForegroundColor Gray
}

# 2. Remove type hints
Write-Host "`n[2/7] Removing .pyi type hints..." -ForegroundColor Green
$pyiFiles = Get-ChildItem -Path $DistPath -Recurse -Include *.pyi -File
$pyiSize = ($pyiFiles | Measure-Object -Property Length -Sum).Sum / 1MB
if ($pyiFiles.Count -gt 0) {
    $pyiFiles | Remove-Item -Force
    Write-Host "  Removed $($pyiFiles.Count) files, saved $([math]::Round($pyiSize, 2)) MB"
} else {
    Write-Host "  No .pyi files found (already optimized)" -ForegroundColor Gray
}

# 3. Remove __pycache__
Write-Host "`n[3/7] Removing __pycache__ caches..." -ForegroundColor Green
$pycacheDirs = Get-ChildItem -Path $DistPath -Recurse -Directory -Filter "__pycache__"
$pycacheSize = 0
foreach ($dir in $pycacheDirs) {
    $size = (Get-ChildItem -Path $dir.FullName -Recurse -File | Measure-Object -Property Length -Sum).Sum
    $pycacheSize += $size
    Remove-Item -Path $dir.FullName -Recurse -Force
}
if ($pycacheDirs.Count -gt 0) {
    Write-Host "  Removed $($pycacheDirs.Count) directories, saved $([math]::Round($pycacheSize / 1MB, 2)) MB"
} else {
    Write-Host "  No __pycache__ found (already optimized)" -ForegroundColor Gray
}

# 4. Remove test directories
Write-Host "`n[4/7] Removing test/tests directories..." -ForegroundColor Green
$testDirs = Get-ChildItem -Path $DistPath -Recurse -Directory | Where-Object { $_.Name -match '^tests?$' }
$testSize = 0
foreach ($dir in $testDirs) {
    $size = (Get-ChildItem -Path $dir.FullName -Recurse -File | Measure-Object -Property Length -Sum).Sum
    $testSize += $size
    Remove-Item -Path $dir.FullName -Recurse -Force
}
if ($testDirs.Count -gt 0) {
    Write-Host "  Removed $($testDirs.Count) directories, saved $([math]::Round($testSize / 1MB, 2)) MB"
} else {
    Write-Host "  No test directories found (already optimized)" -ForegroundColor Gray
}

# 5. Remove docs and examples
Write-Host "`n[5/7] Removing docs/examples directories..." -ForegroundColor Green
$docDirs = Get-ChildItem -Path $DistPath -Recurse -Directory | Where-Object { $_.Name -match '^(docs|examples|samples|demo)$' }
$docSize = 0
foreach ($dir in $docDirs) {
    $size = (Get-ChildItem -Path $dir.FullName -Recurse -File | Measure-Object -Property Length -Sum).Sum
    $docSize += $size
    Remove-Item -Path $dir.FullName -Recurse -Force
}
if ($docDirs.Count -gt 0) {
    Write-Host "  Removed $($docDirs.Count) directories, saved $([math]::Round($docSize / 1MB, 2)) MB"
} else {
    Write-Host "  No documentation directories found (already optimized)" -ForegroundColor Gray
}

# 6. Remove .pyc files
Write-Host "`n[6/7] Removing .pyc bytecode..." -ForegroundColor Green
$pycFiles = Get-ChildItem -Path $DistPath -Recurse -Include *.pyc -File
$pycSize = ($pycFiles | Measure-Object -Property Length -Sum).Sum / 1MB
if ($pycFiles.Count -gt 0) {
    $pycFiles | Remove-Item -Force
    Write-Host "  Removed $($pycFiles.Count) files, saved $([math]::Round($pycSize, 2)) MB"
} else {
    Write-Host "  No .pyc files found (already optimized)" -ForegroundColor Gray
}

# 7. Trim .dist-info metadata
Write-Host "`n[7/7] Trimming .dist-info metadata..." -ForegroundColor Green
$distInfoDirs = Get-ChildItem -Path $DistPath -Recurse -Directory -Filter "*.dist-info"
$removedCount = 0
$removedSize = 0
foreach ($infoDir in $distInfoDirs) {
    # Only remove install-time bookkeeping files; keep METADATA and entry_points.txt (read at runtime by importlib.metadata; deleting them breaks plugin discovery)
    $filesToRemove = @("RECORD", "INSTALLER", "direct_url.json")
    foreach ($fileName in $filesToRemove) {
        $file = Join-Path $infoDir.FullName $fileName
        if (Test-Path $file) {
            $size = (Get-Item $file).Length
            $removedSize += $size
            Remove-Item $file -Force
            $removedCount++
        }
    }
}
if ($removedCount -gt 0) {
    Write-Host "  Removed $removedCount metadata files, saved $([math]::Round($removedSize / 1MB, 2)) MB"
} else {
    Write-Host "  No removable metadata found (already optimized)" -ForegroundColor Gray
}

# Measure final size
$FinalSize = (Get-ChildItem -Path $DistPath -Recurse -File | Measure-Object -Property Length -Sum).Sum / 1MB
$SavedSize = $InitialSize - $FinalSize
$SavedPercent = if ($InitialSize -gt 0) { ($SavedSize / $InitialSize) * 100 } else { 0 }

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Cleanup complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Initial size: $([math]::Round($InitialSize, 2)) MB" -ForegroundColor Yellow
Write-Host "Final size: $([math]::Round($FinalSize, 2)) MB" -ForegroundColor Green
Write-Host "Space saved: $([math]::Round($SavedSize, 2)) MB ($([math]::Round($SavedPercent, 1))%)" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

# Compare with the reference project
Write-Host "[Reference comparison]" -ForegroundColor Yellow
Write-Host "Reference project total size: 323 MB (includes heavyweight libraries such as PyQt, OpenCV, Playwright)" -ForegroundColor Gray
Write-Host "If your project is pure Tkinter + standard library, the target should be 80-150 MB" -ForegroundColor Gray
```

**Expected effect**: saves **15-30%** of the size

### 6. DLL Dependency Analysis Tool

**Save as `analyze_dlls.py` (used to find the biggest space consumers)**:

```python
"""
DLL dependency analysis tool
Based on the reference project's DLL management strategy; helps identify the biggest space consumers and suggests optimizations
"""
import sys
from pathlib import Path

def analyze_dlls(dist_path: str):
    """Analyze the DLL dependencies in the dist directory"""
    dist_dir = Path(dist_path)

    if not dist_dir.exists():
        print(f"[ERROR] Directory does not exist: {dist_path}")
        return

    print("=" * 70)
    print("DLL dependency analysis (reference project strategy)")
    print("=" * 70)

    # Collect all DLLs
    dll_files = list(dist_dir.rglob("*.dll"))

    if not dll_files:
        print("\nNo DLL files found")
        return

    # Sort by size
    dll_data = [(dll, dll.stat().st_size) for dll in dll_files]
    dll_data.sort(key=lambda x: x[1], reverse=True)

    total_size = sum(size for _, size in dll_data)

    print(f"\nTotal DLL count: {len(dll_files)}")
    print(f"Total DLL size: {total_size / 1024 / 1024:.2f} MB\n")

    # Reference project comparison
    print("[Reference comparison] Reference project's DLLs:")
    print("  - Total count: 71")
    print("  - Total size: 93.23 MB")
    print("  - Largest: libopenblas (26.85 MB), opengl32sw (15.25 MB)\n")

    # Analyze DLLs larger than 3MB
    large_dlls = [(dll, size) for dll, size in dll_data if size > 3 * 1024 * 1024]

    if large_dlls:
        print("=" * 70)
        print("WARNING:  DLLs larger than 3MB (focus here)")
        print("=" * 70)

        for dll, size in large_dlls:
            size_mb = size / 1024 / 1024
            relative_path = dll.relative_to(dist_dir)
            name_lower = dll.name.lower()

            print(f"\n{size_mb:8.2f} MB  {dll.name}")
            print(f"           Location: {relative_path.parent}")

            # Optimization suggestions
            suggestions = get_optimization_suggestion(name_lower)
            if suggestions:
                for suggestion in suggestions:
                    print(f"            {suggestion}")

    # Check for redundant DLLs
    print("\n" + "=" * 70)
    print(" Redundancy check")
    print("=" * 70)

    # Check for debug builds (match only known debug runtimes; release DLLs ending in d, such as libiomp5md.dll, must not be deleted)
    known_debug = {'ucrtbased', 'vcruntime140d', 'vcruntime140_1d', 'msvcp140d'}
    stems = {dll.stem.lower() for dll, _ in dll_data}
    debug_dlls = [dll for dll, _ in dll_data
                  if dll.stem.lower() in known_debug
                  or (dll.stem.lower().startswith('qt5') and dll.stem.lower().endswith('d')
                      and dll.stem.lower()[:-1] in stems)]
    if debug_dlls:
        print(f"\nWARNING:  Found {len(debug_dlls)} suspected debug-build DLLs (verify before deleting):")
        for dll in debug_dlls:
            print(f"  - {dll.name}")
    else:
        print("\nPASS: No debug-build DLLs found (already optimized)")

    # VC++ Runtime
    vc_runtimes = [dll for dll, _ in dll_data if 'vcruntime' in dll.name.lower() or 'msvcp' in dll.name.lower()]
    if vc_runtimes:
        print(f"\n[VC++ Runtime libraries] Found {len(vc_runtimes)}:")
        for dll in vc_runtimes:
            size_mb = dll.stat().st_size / 1024 / 1024
            print(f"  - {dll.name} ({size_mb:.2f} MB)")
        print("   These are required; the reference project includes them too")

    # Full DLL list
    print("\n" + "=" * 70)
    print(" Full DLL list (sorted by size, top 20)")
    print("=" * 70)
    print(f"\n{'Size (MB)':>10}  {'File name':<30}  Location")
    print("-" * 70)

    for dll, size in dll_data[:20]:
        size_mb = size / 1024 / 1024
        relative_path = dll.relative_to(dist_dir)
        location = str(relative_path.parent) if relative_path.parent != Path('.') else "root"
        print(f"{size_mb:10.2f}  {dll.name:<30}  {location}")

    if len(dll_data) > 20:
        remaining_size = sum(size for _, size in dll_data[20:]) / 1024 / 1024
        print(f"... {len(dll_data) - 20} more DLLs, {remaining_size:.2f} MB in total")


def get_optimization_suggestion(dll_name: str) -> list:
    """Give optimization suggestions based on the DLL name"""
    suggestions = []

    if "openblas" in dll_name or "mkl" in dll_name:
        suggestions.append("Math library; the reference project's libopenblas is 26.85 MB")
        suggestions.append("If you don't need high-performance computing, consider a lighter build")

    elif "opencv" in dll_name or "ffmpeg" in dll_name:
        suggestions.append("OpenCV-related; the reference project's opencv_videoio_ffmpeg is 18.48 MB")
        suggestions.append("Consider opencv-python-headless")

    elif "qt5" in dll_name or "qt6" in dll_name or "pyside" in dll_name:
        suggestions.append("Qt library; the reference project's Qt5Core is 5.13 MB")
        suggestions.append("Unneeded modules can be excluded (WebEngine, 3D, Charts)")

    elif "opengl" in dll_name and "sw" in dll_name:
        suggestions.append("OpenGL software renderer; the reference project kept it (15.25 MB)")
        suggestions.append("Usually safe to delete (hardware rendering is used)")

    elif "d3dcompiler" in dll_name:
        suggestions.append("DirectX compiler; 3.53 MB in the reference project")

    elif "mfc140" in dll_name:
        suggestions.append("MFC library; 4.89 MB in the reference project")

    return suggestions


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python analyze_dlls.py <dist directory path>")
        print("Example: python analyze_dlls.py dist/main.dist")
        sys.exit(1)

    analyze_dlls(sys.argv[1])
```

**Usage**:
```bash
python analyze_dlls.py dist/main.dist   # directory name = main module name + .dist
```

---

## Complete Optimization Workflow

### Step 1: Edit the build script configuration

Edit `build_optimized.bat` and change these 3 lines:

```batch
REM change to the actual name
set APP_NAME=YourAppName
REM your main program file
set MAIN_FILE=main.py
REM your icon file
set ICON_FILE=icon.ico
```

### Step 2: One-click build + slimming

```bash
# Run in the project root
build_optimized.bat
```

### Step 3: Analyze DLL dependencies

```bash
python analyze_dlls.py dist/main.dist   # directory name = main module name + .dist
```

### Step 4: Optimize based on the analysis

**If you use OpenCV** → switch to the headless build
```bash
pip uninstall opencv-python
pip install opencv-python-headless
```

**If you use Qt** → exclude unneeded modules
```batch
# Add to the build command
--nofollow-import-to=PyQt5.QtWebEngine,PyQt5.Qt3D,PyQt5.QtCharts
```

**Delete the software renderer** (if not needed)
```powershell
# Run in the dist directory
Remove-Item "opengl32sw.dll" -Force
```

---

## VC++ Runtime Handling Options

### Option 1: Statically link libpython (does not solve the VC++ runtime)
```bash
nuitka --static-libpython=yes ...
```
> This option only statically links the Python library itself (default `auto`, enabled only when known to work); it does **not** bundle the VC++ runtime into the program. For a clean system missing the VC++ runtime, use Option 2.

### Option 2: Bundle the runtime installer (recommended for commercial releases)
Add to the Inno Setup script:

```iss
; WARNING: The VC++ runtime architecture must match the Python/Nuitka build architecture.
; This skill recommends 32-bit Python, so it bundles vc_redist.x86.exe by default;
; if you compile with 64-bit Python, change both occurrences below to vc_redist.x64.exe.
; Keep the redistributable outside dist\ (build_optimized.bat deletes dist\ on every build).
; {#SourcePath} is the folder of the .iss script, with a trailing backslash.
[Files]
Source: "{#SourcePath}redist\vc_redist.x86.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall

[Run]
Filename: "{tmp}\vc_redist.x86.exe"; Parameters: "/quiet /norestart"; StatusMsg: "Installing runtime libraries..."; Flags: waituntilterminated
```

> Download: [Microsoft Visual C++ Redistributable](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist)

---

## Inno Setup Script Template (ultimate commercial edition)

```iss
; =====================================================================
;  WARNING: Commercial-grade Python installer script (Inno Setup 7.0.2+; see the [Languages] note for 6.x)
;  Features: LZMA2 extreme compression | Simplified Chinese UI | Full metadata | Residue-free uninstall
;  Reference: reference project (323 MB, LZMA2 compression)
; =====================================================================

; --- 1. Parameter definitions ---
#define MyAppName        "{{APP_NAME}}"
#define MyAppVersion     "{{APP_VERSION}}"
#define MyAppPublisher   "{{PUBLISHER}}"
#define MyAppURL         "{{APP_URL}}"
#define MyAppExeName     "{{EXE_NAME}}"
#define MySourceDir      "{{SOURCE_DIR}}"
#define MyOutputDir      "{{OUTPUT_DIR}}"
;#define MyIconPath      "{{ICON_PATH}}"

[Setup]
; --- Identity ---
AppId={{APP_GUID}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}

; --- Install path and privileges ---
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableDirPage=no
DisableProgramGroupPage=no
PrivilegesRequired=admin

; --- Output settings ---
OutputDir={#MyOutputDir}
OutputBaseFilename=Setup_{#MyAppName}_v{#MyAppVersion}

; --- Visual experience ---
WizardStyle=modern
#ifdef MyIconPath
SetupIconFile={#MyIconPath}
UninstallDisplayIcon={app}\{#MyAppExeName}
#endif

; ---  Core compression (based on the reference project) ---
Compression=lzma2/ultra64
SolidCompression=yes
LZMAUseSeparateProcess=yes

; --- Architecture ---
; Note: set this only for 64-bit Python builds. This skill recommends 32-bit Python —
; for 32-bit builds keep it commented out, so the app installs as 32-bit and matches the vc_redist.x86.exe bundled above.
; Uncomment only when compiling with 64-bit Python.
;ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
; ChineseSimplified.isl ships with Inno Setup 7.0.2 and later. On 6.5.0 to 7.0.1, download it from
; https://jrsoftware.org/files/istrans/ into the compiler's Languages folder first, or ISCC stops with a missing-file error.
Name: "chinesesimplified"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"

[Files]
Source: "{#MySourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[UninstallDelete]
; Do not use a "{app}\*" wildcard delete: if the user installs into an existing/shared directory, data gets deleted by mistake (Inno officially advises against it).
; Inno automatically uninstalls the files it installed; list only directories the program generates at runtime here.
Type: filesandordirs; Name: "{app}\logs"
Type: filesandordirs; Name: "{app}\cache"

[Icons]
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent
```

---

## Placeholder Reference

| Placeholder | Description | Example value |
|--------|------|--------|
| `{{APP_NAME}}` | Display name of the software | `RedInk Annotator` |
| `{{APP_VERSION}}` | Version number | `1.0.0` |
| `{{PUBLISHER}}` | Publisher/company name | `MyCompany` |
| `{{APP_URL}}` | Website URL | `https://example.com` |
| `{{EXE_NAME}}` | Main program file name | `RedInk.exe` |
| `{{SOURCE_DIR}}` | Nuitka dist folder path | `D:\project\dist\RedInk.dist` |
| `{{OUTPUT_DIR}}` | Installer output path | `D:\project\output` |
| `{{ICON_PATH}}` | Icon file path | `D:\project\icon.ico` |
| `APP_GUID` | **Must be a newly generated unique GUID** (without braces); keep the leading double `{{` | `8F6A2D3B-...` (generate with Inno Setup "Tools > Generate GUID", then strip the surrounding braces) |

---

## FAQ

### Q1: Nothing happens when double-clicking the program after installation?
1. Open CMD and run the exe manually to see the error message
2. Check whether the VC++ runtime is missing
3. Check whether the Nuitka build succeeded

### Q2: The installer is too large?
**How to optimize**:
1. Compile with 32-bit Python (saves 20-30%)
2. Apply the reference project's module exclusion list
3. Enable the Anti-Bloat plugin
4. Run the dist folder slimming script
5. Analyze DLLs and remove unnecessary large files

### Q3: False positives from antivirus software?
**Solutions**:
- Submit to major antivirus vendors for whitelisting
- Buy a code-signing certificate (recommended: Sectigo, DigiCert)
- Avoid UPX compression

### Q4: "Windows protected your PC" appears during installation?
- Both EV and OV certificates now need to build SmartScreen reputation gradually (EV no longer gets immediate trust)
- Consider Azure Artifact Signing, or distribute through the Microsoft Store

---

## Field Troubleshooting Log (updated 2026-02-07)

- **After installation, python3xx.dll is reported missing**: you must use Nuitka `--standalone`; confirm the dll exists in dist; do not build a single-file version.
- **Nothing happens when clicked after installation**: GUI startup may be blocked by heavy dependencies; defer importing heavy dependencies until "start export"; add logging to investigate.
- **Nuitka + MinGW errors on non-ASCII paths**: copy the source to an ASCII directory before compiling; set `PYTHONIOENCODING=utf-8`.
- **Inno Setup warns that `x64` is deprecated (only when a 64-bit build needs 64-bit install mode)**: change it to `ArchitecturesInstallIn64BitMode=x64compatible`; 32-bit builds don't need this.
- **`--disable-console` is deprecated**: use `--windows-console-mode=disable` instead.
- **`_nuitka_temp.exe` appears in dist**: exclude it in [Files].

---

## Expected Optimization Results

| Optimization combination | Size reduction | Startup improvement | Risk level |
|----------|----------|----------|----------|
| Basic build | Baseline | Baseline | None |
| + `--lto=yes` | 5-10% | 10-20% | PASS: None |
| + anti-bloat | 15-25% | - | PASS: None |
| + module exclusion | 20-35% | 5% | PASS: None |
| + dist slimming | 25-40% | - | PASS: None |
| + 32-bit build | 40-60% | - | PASS: None |
| **All combined** | **45-65%** | **15-25%** | PASS: **No risk** |

> WARNING: **UPX compression is not recommended**: although it can shrink the size further, it very easily triggers antivirus false positives.

---

**Optimized from the reference project's real-world experience — helping you build commercial-grade installers!**
