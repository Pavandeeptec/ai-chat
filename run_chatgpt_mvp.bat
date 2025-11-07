@echo off
echo ========================================
echo    ChatGPT MVP - Starting Application
echo ========================================
echo.

REM Check if venv exists
if not exist "backend\venv\" (
    echo [ERROR] Virtual environment not found!
    echo Please run the following commands first:
    echo.
    echo   cd backend
    echo   python -m venv venv
    echo   venv\Scripts\activate
    echo   pip install -r requirements.txt
    echo.
    pause
    exit /b 1
)

REM Check if .env exists
if not exist ".env" (
    echo [WARNING] .env file not found!
    echo Please create .env file with your OpenAI API key
    echo.
    pause
)

echo [1/3] Starting Backend Server...
start "Backend Server" cmd /k "cd backend && venv\Scripts\activate && echo Backend starting on http://localhost:8000 && uvicorn app:app --reload"

echo [2/3] Waiting for backend to initialize...
timeout /t 5 /nobreak > nul

echo [3/3] Starting Streamlit Frontend...
start "Streamlit Frontend" cmd /k "cd frontend && ..\backend\venv\Scripts\activate && echo Frontend starting on http://localhost:8501 && streamlit run app.py"

echo [4/4] Opening browser...
timeout /t 8 /nobreak > nul
start http://localhost:8501

echo.
echo ========================================
echo    Application Started Successfully!
echo ========================================
echo.
echo Backend API:  http://localhost:8000
echo Frontend UI:  http://localhost:8501
echo.
echo Two terminal windows have been opened:
echo - Backend Server (FastAPI)
echo - Streamlit Frontend
echo.
echo To stop the servers, close both terminal windows.
echo.
echo Press any key to close this window...
pause > nul
