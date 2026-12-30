@echo off
rem ============================================================================
rem devcmd.bat - wrap a command in a initialized MSVC + Qt 6 + Ninja env.
rem
rem Usage:
rem   tools\windows\devcmd.bat cmake --preset debug
rem   tools\windows\devcmd.bat cmake --build --preset debug
rem   tools\windows\devcmd.bat ctest --preset debug
rem
rem Environment overrides (all optional):
rem   QT_DIR     Qt MSVC kit root (folder containing bin\qmake6.exe)
rem   VS_DIR     Visual Studio installation root (folder with VC\Auxiliary\Build)
rem   VC_ARCH    vcvarsall architecture (default x64)
rem   NINJA_DIR  directory containing ninja.exe
rem ============================================================================
setlocal EnableExtensions

set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%..\..") do set "REPO_ROOT=%%~fI"

rem --- 1. Locate Qt (version-agnostic probe, no hard-coded kit path) ------------
if not defined QT_DIR (
    for /f "delims=" %%Q in ('python "%REPO_ROOT%\tools\find_env.py" --qt-dir 2^>nul') do set "QT_DIR=%%Q"
)
rem Last-resort fallback if python is unavailable; override with QT_DIR.
if not defined QT_DIR set "QT_DIR=C:\Qt\6.11.1\msvc2022_64"

rem --- 2. Locate Visual Studio (vswhere first, then well-known editions) -------
if not defined VS_DIR (
    set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
    if exist "%VSWHERE%" (
        for /f "delims=" %%V in ('"%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath 2^>nul') do (
            if not defined VS_DIR set "VS_DIR=%%V"
        )
    )
)
if not defined VS_DIR (
    for %%V in (
        "%ProgramFiles%\Microsoft Visual Studio\18\Enterprise"
        "%ProgramFiles%\Microsoft Visual Studio\18\Professional"
        "%ProgramFiles%\Microsoft Visual Studio\18\Community"
        "%ProgramFiles%\Microsoft Visual Studio\2022\Enterprise"
        "%ProgramFiles%\Microsoft Visual Studio\2022\Professional"
        "%ProgramFiles%\Microsoft Visual Studio\2022\Community"
        "%ProgramFiles(x86)%\Microsoft Visual Studio\2022\BuildTools"
    ) do (
        if not defined VS_DIR (
            if exist "%%~V\VC\Auxiliary\Build\vcvarsall.bat" set "VS_DIR=%%~V"
        )
    )
)
if not defined VS_DIR (
    echo ERROR: no Visual Studio installation with VC tools found.
    echo        Install "Desktop development with C++" or set VS_DIR.
    exit /b 1
)
if not exist "%VS_DIR%\VC\Auxiliary\Build\vcvarsall.bat" (
    echo ERROR: vcvarsall.bat not found under "%VS_DIR%".
    echo        Set VS_DIR to your Visual Studio installation root.
    exit /b 1
)
if not defined VC_ARCH set "VC_ARCH=x64"

echo [devcmd] VS: %VS_DIR% (%VC_ARCH%)
call "%VS_DIR%\VC\Auxiliary\Build\vcvarsall.bat" %VC_ARCH%
if errorlevel 1 exit /b 1

rem --- 3. Verify Qt and extend PATH -------------------------------------------
if not exist "%QT_DIR%\bin\qmake6.exe" (
    echo ERROR: Qt kit not found under "%QT_DIR%" ^(missing bin\qmake6.exe^).
    echo        Set QT_DIR to a Qt 6 MSVC kit root.
    exit /b 1
)
echo [devcmd] Qt: %QT_DIR%
set "PATH=%QT_DIR%\bin;%PATH%"

if not defined NINJA_DIR (
    for %%N in (
        "%QT_DIR%\..\..\Tools\Ninja"
        "%QT_DIR%\..\Tools\Ninja"
        "C:\Qt\Tools\Ninja"
    ) do (
        if not defined NINJA_DIR (
            if exist "%%~N\ninja.exe" set "NINJA_DIR=%%~N"
        )
    )
)
if defined NINJA_DIR (
    set "PATH=%NINJA_DIR%;%PATH%"
)

where cmake >nul 2>nul
if errorlevel 1 (
    for %%C in (
        "%QT_DIR%\..\..\Tools\CMake_64\bin"
        "C:\Qt\Tools\CMake_64\bin"
    ) do (
        if exist "%%~C\cmake.exe" (
            set "PATH=%%~C;%PATH%"
            goto :cmake_found
        )
    )
    echo ERROR: cmake not found on PATH or under Qt Tools.
    exit /b 1
)
:cmake_found

rem --- 4. Run the requested command and propagate its exit code ----------------
if "%~1"=="" (
    echo Usage: tools\windows\devcmd.bat ^<command^> [args...]
    exit /b 1
)
call %*
exit /b %ERRORLEVEL%
