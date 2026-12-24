@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"
if errorlevel 1 goto :fail
title EndoHelper Win7 onedir build

set LOG=build_win7_onedir.log
echo ==== %date% %time% ==== > "%LOG%"

set "BUILD_ARCH=%~2"
if not defined BUILD_ARCH set "BUILD_ARCH=x64"
if /i "%BUILD_ARCH%"=="x64" goto :arch_ready
if /i "%BUILD_ARCH%"=="x86" goto :arch_ready
echo ERROR: unsupported architecture "%BUILD_ARCH%". Use x64 or x86.
echo ERROR: unsupported architecture "%BUILD_ARCH%". >> "%LOG%"
goto :fail

:arch_ready
set "VENV_DIR=venv38"
set "PY_LAUNCHER=py -3.8"
set "EXPECTED_BITS=64"
set "DIST_ROOT=dist"
set "PYINSTALLER_EXTRA="
if /i "%BUILD_ARCH%"=="x86" goto :arch_x86
goto :arch_config_done

:arch_x86
set "VENV_DIR=venv38_x86"
set "PY_LAUNCHER=py -3.8-32"
set "EXPECTED_BITS=32"
set "DIST_ROOT=dist\x86"
set "PYINSTALLER_EXTRA=--workpath build\x86 --distpath dist\x86"

:arch_config_done
echo Build architecture: %BUILD_ARCH% >> "%LOG%"

where py >nul 2>nul
if errorlevel 1 (
  echo Python launcher not found. Install Python 3.8.10 %BUILD_ARCH% and retry.
  echo Python launcher not found. >> "%LOG%"
  goto :fail
)

%PY_LAUNCHER% -c "import sys; sys.exit(0 if sys.version_info[:2]==(3,8) and (64 if sys.maxsize > 2**32 else 32)==%EXPECTED_BITS% else 1)" >> "%LOG%" 2>&1
if errorlevel 1 (
  echo Python 3.8 %BUILD_ARCH% is not available. Install Python 3.8.10 %BUILD_ARCH% and retry.
  echo Python 3.8 %BUILD_ARCH% is not available. >> "%LOG%"
  goto :fail
)

if not exist "%VENV_DIR%\Scripts\python.exe" (
  %PY_LAUNCHER% -m venv "%VENV_DIR%" >> "%LOG%" 2>&1
  if errorlevel 1 goto :fail
)

set "VENV_PYTHON=%VENV_DIR%\Scripts\python.exe"
if not exist "%VENV_PYTHON%" (
  echo ERROR: %VENV_DIR%\Scripts\python.exe not found after virtualenv creation. >> "%LOG%"
  echo ERROR: failed to initialize Python virtual environment.
  goto :fail
)

"%VENV_PYTHON%" -c "import sys; sys.exit(0 if sys.version_info[:2]==(3,8) and (64 if sys.maxsize > 2**32 else 32)==%EXPECTED_BITS% else 1)" >> "%LOG%" 2>&1
if errorlevel 1 (
  echo ERROR: %VENV_DIR% does not match %BUILD_ARCH% Python 3.8 %EXPECTED_BITS%-bit. >> "%LOG%"
  echo ERROR: %VENV_DIR% does not match %BUILD_ARCH%. Remove it and retry.
  goto :fail
)

"%VENV_PYTHON%" -m pip install --upgrade pip==23.2.1 >> "%LOG%" 2>&1
if errorlevel 1 goto :fail
"%VENV_PYTHON%" -m pip install -r requirements-win7.txt >> "%LOG%" 2>&1
if errorlevel 1 goto :fail

set "APP_VERSION=%~1"
if not defined APP_VERSION set /p "APP_VERSION=Enter release version ^(for example 1.0.1^): "
if not defined APP_VERSION (
  echo ERROR: release version is required. >> "%LOG%"
  echo ERROR: release version is required.
  goto :fail
)
echo Release version: %APP_VERSION% >> "%LOG%"
"%VENV_PYTHON%" -c "import os; from pathlib import Path; p=Path(r'endohelper\__init__.py'); v=os.environ['APP_VERSION'].strip(); t=p.read_text(encoding='utf-8'); q=chr(34); k='__version__ = ' + q; s=t.index(k) + len(k); e=t.index(q, s); p.write_text(t[:s] + v + t[e:], encoding='utf-8')" >> "%LOG%" 2>&1
if errorlevel 1 (
  echo ERROR: failed to write release version into endohelper\__init__.py. >> "%LOG%"
  echo ERROR: failed to write release version into endohelper\__init__.py.
  goto :fail
)

if /i "%BUILD_ARCH%"=="x86" goto :skip_changelog_check
if not exist update_changelog.txt (
  echo ERROR: update_changelog.txt not found. >> "%LOG%"
  echo ERROR: update_changelog.txt not found. Update release notes before build.
  goto :fail
)

:skip_changelog_check
"%VENV_PYTHON%" -m PyInstaller EndoHelper.spec --noconfirm --clean %PYINSTALLER_EXTRA% >> "%LOG%" 2>&1
if errorlevel 1 goto :fail

"%VENV_PYTHON%" -m PyInstaller EndoHelperUpdater.spec --noconfirm --clean %PYINSTALLER_EXTRA% >> "%LOG%" 2>&1
if errorlevel 1 goto :fail

if not exist "%DIST_ROOT%" mkdir "%DIST_ROOT%" >> "%LOG%" 2>&1
if not exist "%DIST_ROOT%\EndoHelper" mkdir "%DIST_ROOT%\EndoHelper" >> "%LOG%" 2>&1

copy /y "%DIST_ROOT%\EndoHelperUpdater.exe" "%DIST_ROOT%\EndoHelper\EndoHelperUpdater.exe" >> "%LOG%" 2>&1
if errorlevel 1 goto :fail

"%VENV_PYTHON%" scripts\win7_spec_support.py "%DIST_ROOT%\EndoHelper" >> "%LOG%" 2>&1
if errorlevel 1 (
  echo ERROR: built distribution failed architecture or UCRT verification. >> "%LOG%"
  echo ERROR: built distribution failed architecture or UCRT verification.
  goto :fail
)

if /i "%BUILD_ARCH%"=="x86" goto :portable_done

if not exist dist\updates mkdir dist\updates >> "%LOG%" 2>&1

"%VENV_PYTHON%" scripts\build_update_bundle.py --dist-dir dist\EndoHelper --output-dir dist\updates --changelog-file update_changelog.txt >> "%LOG%" 2>&1
if errorlevel 1 goto :fail

set "UPDATE_BUNDLE_PATH=dist\updates\EndoHelper-%APP_VERSION%-full-update.zip"
if not exist "%UPDATE_BUNDLE_PATH%" (
  for %%F in (dist\updates\EndoHelper-%APP_VERSION%-*-update.zip) do (
    set "UPDATE_BUNDLE_PATH=%%~fF"
  )
)
if not exist "%UPDATE_BUNDLE_PATH%" (
  echo ERROR: update bundle not found for standalone updater build. >> "%LOG%"
  echo ERROR: update bundle not found after build_update_bundle.py.
  goto :fail
)

set "STANDALONE_UPDATER_NAME=EndoHelperUpdater-%APP_VERSION%"
set "ENDOHELPER_EMBEDDED_BUNDLE_PATH=%UPDATE_BUNDLE_PATH%"
set "ENDOHELPER_UPDATER_EXE_NAME=%STANDALONE_UPDATER_NAME%"
"%VENV_PYTHON%" -m PyInstaller EndoHelperUpdater.spec --noconfirm --clean >> "%LOG%" 2>&1
if errorlevel 1 goto :fail

if not exist "dist\%STANDALONE_UPDATER_NAME%.exe" (
  echo ERROR: standalone updater exe not found after PyInstaller. >> "%LOG%"
  echo ERROR: standalone updater build did not produce dist\%STANDALONE_UPDATER_NAME%.exe.
  goto :fail
)

copy /y "dist\%STANDALONE_UPDATER_NAME%.exe" "dist\updates\%STANDALONE_UPDATER_NAME%.exe" >> "%LOG%" 2>&1
if errorlevel 1 goto :fail

set "ENDOHELPER_EMBEDDED_BUNDLE_PATH="
set "ENDOHELPER_UPDATER_EXE_NAME="

echo Done. Output: dist\EndoHelper and dist\updates
echo Success. >> "%LOG%"
endlocal
pause
exit /b 0

:portable_done
echo Done. Output: %DIST_ROOT%\EndoHelper
echo Success. >> "%LOG%"
endlocal
pause
exit /b 0

:fail
echo Build failed. See %LOG% for details.
echo Build failed. >> "%LOG%"
endlocal
pause
exit /b 1
