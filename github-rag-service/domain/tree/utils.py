import platform
import subprocess
from pathlib import Path


def build_tree_command() -> list[str]:
    system = platform.system()

    if system == "Windows":
        return ["tree", "/F", "/A"]

    if system == "Linux":
        return ["tree", "-h", "--dirsfirst"]

    raise OSError(
        f"Unsupported operating system for repository tree generation: {system}"
    )


def generate_tree(clone_path: str) -> str:
    path = Path(clone_path).resolve()

    if not path.exists():
        raise FileNotFoundError(
            f"Repository clone path does not exist: {path}"
        )

    if not path.is_dir():
        raise NotADirectoryError(
            f"Repository clone path is not a directory: {path}"
        )

    command = build_tree_command()

    try:
        result = subprocess.run(
            command,
            cwd=path,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=True,
        )

    except FileNotFoundError as exc:
        raise RuntimeError(
            "The 'tree' command is not installed or is not available "
            "in PATH. Install 'tree' on the host/container."
        ) from exc
    except subprocess.CalledProcessError as exc:
        stderr = exc.stderr.strip()

        raise RuntimeError(
            f"Failed to generate repository tree: {stderr}" if stderr else "Failed to generate repository tree"
        ) from exc

    return result.stdout.strip()