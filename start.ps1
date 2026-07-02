# Path to your virtual environment activation script
$venv = "D:\agentic-ai-lab\1\Scripts\Activate.ps1"

# ==========================
# Auth Service (Port 1000)
# ==========================
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "& {
        `$Host.UI.RawUI.WindowTitle = 'AUTH SERVICE :1000'

        Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
        & '$venv'

        Set-Location 'D:\agentic-ai-lab\auth_service'

        python manage.py runserver 1000
    }"
)

# ==========================
# GitHub RAG Service (Port 2000)
# ==========================
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "& {
        `$Host.UI.RawUI.WindowTitle = 'GITHUB RAG SERVICE :2000'

        Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
        & '$venv'

        Set-Location 'D:\agentic-ai-lab\github-rag-service'

        uvicorn main:app --reload --port 2000
    }"
)