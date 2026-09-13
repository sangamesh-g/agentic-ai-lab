@echo off

REM ==========================================
REM Start Auth Service - Port 1000
REM ==========================================
start "AUTH SERVICE :1000" powershell -NoExit -ExecutionPolicy Bypass -Command ^
"Set-Location 'D:\agentic-ai-lab\auth_service'; ^
& 'D:\agentic-ai-lab\1\Scripts\Activate.ps1'; ^
python manage.py runserver 1000"


REM ==========================================
REM Start GitHub RAG Service - Port 2000
REM ==========================================
start "GITHUB RAG SERVICE :2000" powershell -NoExit -ExecutionPolicy Bypass -Command ^
"Set-Location 'D:\agentic-ai-lab\github-rag-service'; ^
& 'D:\agentic-ai-lab\1\Scripts\Activate.ps1'; ^
uvicorn main:app --reload --port 2000"