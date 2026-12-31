@echo off
rem basic_scrapper: double-click for the menu, or run: startup.bat setup|run|run2|build|clean
rem "startup.bat clean /y" cleans without asking.
setlocal EnableExtensions
cd /d "%~dp0" || exit /b 1
title basic_scrapper
if "%~1"=="" goto menu
set "ACT="
for %%A in (setup run run2 build clean) do if /i "%~1"=="%%A" set "ACT=%%A"
if not defined ACT (
    echo Unknown option: %~1
    exit /b 1
)
call :%ACT% %2
exit /b %errorlevel%

:menu
echo.
echo ==== basic_scrapper ====
echo   1  Set up the environment
echo   2  Scrape books
echo   3  Scrape quotes
echo   4  Build the exe (single file)
echo   5  Delete unnecessary files and folders
echo   0  Exit
set "PICK="
set /p "PICK=Choose: "
if not defined PICK exit /b 0
if "%PICK%"=="0" exit /b 0
if "%PICK%"=="1" call :setup
if "%PICK%"=="2" call :run
if "%PICK%"=="3" call :run2
if "%PICK%"=="4" call :build
if "%PICK%"=="5" call :clean
goto menu

:setup
set "PY="
for %%V in (3.13 3.12) do if not defined PY (
    py -%%V -c "import sys" >nul 2>&1 && set "PY=py -%%V"
)
if not defined PY (
    python -c "import sys; sys.exit(sys.version_info < (3, 12))" >nul 2>&1 && set "PY=python"
)
if not defined PY (
    echo Python 3.12 or newer was not found. Get it from https://www.python.org/downloads/
    exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
    echo Creating .venv ...
    %PY% -m venv .venv
)
if not exist ".venv\Scripts\python.exe" (
    echo Could not create .venv.
    exit /b 1
)
echo Installing packages ...
".venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
    echo Installing packages failed. Check the messages above.
    exit /b 1
)
echo Environment ready.
exit /b 0

:run
if not exist ".venv\Scripts\python.exe" call :setup
if not exist ".venv\Scripts\python.exe" exit /b 1
".venv\Scripts\python.exe" scraper.py --source books
if errorlevel 1 echo The program stopped with an error. See the messages above.
exit /b

:run2
if not exist ".venv\Scripts\python.exe" call :setup
if not exist ".venv\Scripts\python.exe" exit /b 1
".venv\Scripts\python.exe" scraper.py --source quotes
if errorlevel 1 echo The program stopped with an error. See the messages above.
exit /b

:build
call :setup
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check pyinstaller
if errorlevel 1 (
    echo Installing PyInstaller failed. Check the messages above.
    exit /b 1
)
echo Building, this can take a few minutes ...
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --log-level WARN --onefile --console --name scraper --distpath dist --workpath build --specpath build --add-data "%CD%\sources;sources" --python-option "X utf8" scraper.py
if errorlevel 1 (
    echo The build failed. See the messages above.
    exit /b 1
)
if not exist "dist\scraper.exe" (
    echo The build did not make dist\scraper.exe.
    exit /b 1
)
if exist "build\" rd /s /q "build"
echo.
echo Built: %CD%\dist\scraper.exe
echo Use it from a terminal: dist\scraper.exe --source books
exit /b 0

:clean
echo This deletes only files that can be made again:
echo   .venv, venv, build, node_modules, __pycache__ and tool caches.
echo Your code, data, settings and finished exe files stay.
if /i not "%~1"=="/y" (
    choice /c YN /m "Delete them now"
    if errorlevel 2 exit /b 0
)
for %%D in (.venv venv build node_modules .pytest_cache .mypy_cache .ruff_cache) do if exist "%%D\" (
    echo Deleting %%D
    rd /s /q "%%D"
)
for /d %%D in (*.egg-info) do rd /s /q "%%D"
for /f "delims=" %%D in ('dir /s /b /ad __pycache__ 2^>nul') do if exist "%%D\" rd /s /q "%%D"
if exist ".venv\" (
    echo Some files are in use. Close the app and clean again.
    exit /b 1
)
echo Clean.
exit /b 0
