# ================================================
# File Hash
# ===============================================
import hashlib


def calculate_file_hash(
    content: str,
) -> str:

    return hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()

# ================================================
# File Hash
# ===============================================
from pathlib import Path


EXTENSION_LANGUAGE_MAP = {
    ".py": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".tsx": "tsx",
    ".java": "java",
    ".go": "go",
    ".rs": "rust",
    ".md": "markdown",
}

def detect_language(
    file_path: str,
) -> str:

    suffix = Path(
        file_path
    ).suffix.lower()

    return EXTENSION_LANGUAGE_MAP.get(
        suffix,
        "unknown",
    )