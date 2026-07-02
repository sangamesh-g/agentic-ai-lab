# ==========================
# Cloudflare Tunnel - Auth Service (Port 1000)
# ==========================
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "& {
        `$Host.UI.RawUI.WindowTitle = 'CLOUDFLARE AUTH TUNNEL :1000'

        cloudflared tunnel --url http://127.0.0.1:1000
    }"
)

# ==========================
# Cloudflare Tunnel - GitHub RAG Service (Port 2000)
# ==========================
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "& {
        `$Host.UI.RawUI.WindowTitle = 'CLOUDFLARE RAG TUNNEL :2000'

        cloudflared tunnel --url http://127.0.0.1:2000
    }"
)