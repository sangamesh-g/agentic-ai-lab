
import os
from pathlib import Path


# Directories that should not be included in the repository tree.
IGNORED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    ".idea",
    ".vscode",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "node_modules",
    "dist",
    "build",
    ".next",
    ".terraform",
}

# Files that should not be included.
IGNORED_FILES = {
    ".DS_Store",
    "Thumbs.db",
}

# Maximum directory depth to prevent excessively large trees.
MAX_DEPTH = 10

# Maximum number of entries in the generated tree.
MAX_ENTRIES = 10000


def generate_tree(clone_path: str) -> str:
    """
    Generate a repository directory tree using Python.

    Compatible with:
        - Windows
        - Linux / Ubuntu
        - Docker
        - AWS EC2

    Args:
        clone_path: Absolute or relative repository path.

    Returns:
        Formatted repository tree as a string.
    """

    root = Path(clone_path).resolve()

    if not root.exists():
        raise FileNotFoundError(
            f"Repository clone path does not exist: {root}"
        )

    if not root.is_dir():
        raise NotADirectoryError(
            f"Repository clone path is not a directory: {root}"
        )

    lines = [root.name]
    entry_count = 0

    for current_root, dirs, files in os.walk(
        root,
        topdown=True,
        followlinks=False,
    ):
        current = Path(current_root)

        relative_path = current.relative_to(root)
        depth = len(relative_path.parts)

        # Stop traversing beyond the configured depth.
        if depth >= MAX_DEPTH:
            dirs.clear()

        # Exclude ignored directories and symlinked directories.
        dirs[:] = sorted(
            directory
            for directory in dirs
            if directory not in IGNORED_DIRS
            and not (current / directory).is_symlink()
        )

        # Exclude ignored files and symlinks.
        files = sorted(
            filename
            for filename in files
            if filename not in IGNORED_FILES
            and not (current / filename).is_symlink()
        )

        if depth == 0:
            prefix = ""
        else:
            prefix = "│   " * (depth - 1)

        # Add directories.
        if depth > 0:
            lines.append(
                f"{prefix}├── {current.name}/"
            )
            entry_count += 1

        # Add files.
        for filename in files:
            if entry_count >= MAX_ENTRIES:
                lines.append("... maximum tree entries reached")
                return "\n".join(lines)

            file_prefix = "│   " * depth

            lines.append(
                f"{file_prefix}├── {filename}"
            )

            entry_count += 1

        if entry_count >= MAX_ENTRIES:
            lines.append("... maximum tree entries reached")
            break

    return "\n".join(lines)
