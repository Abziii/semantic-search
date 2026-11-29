
@echo off
setlocal

cd /d "%~dp0"

echo ==========================================
echo       SEMANTIC SEARCH - ALL TESTS
echo ==========================================

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Python virtual environment not found.
    pause
    exit /b 1
)

set "PYTHON=.venv\Scripts\python.exe"

echo.
echo [1/3] Document Service tests...
set "PYTHONPATH=%CD%\document-service"
"%PYTHON%" -m pytest document-service/tests -v
if errorlevel 1 goto failed

echo.
echo [2/3] Embedding Service tests...
set "PYTHONPATH=%CD%\embedding-service"
"%PYTHON%" -m pytest embedding-service/tests -v
if errorlevel 1 goto failed

echo.
echo [3/3] Gateway integration tests...
set "PYTHONPATH="
"%PYTHON%" -m pytest tests/integration -v
if errorlevel 1 goto failed

echo.
echo ==========================================
echo       ALL TESTS PASSED!
echo ==========================================
pause
exit /b 0

:failed
echo.
echo ==========================================
echo       TESTS FAILED!
echo ==========================================
pause
exit /b 1
