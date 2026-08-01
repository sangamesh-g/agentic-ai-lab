from pathlib import Path
from urllib.parse import urlparse
from typing import Iterator

from git import Repo
from git.objects.blob import Blob
from git.objects.commit import Commit
from git.objects.tree import Tree

import gc
import shutil
import time
from core.config import settings

from domain.github.schemas import (
    GitChangeType,
    GitFileChange,
)


class GitService:

    def __init__(
        self,
        repository_path: str | None = None,
    ):

        self.repository_path = repository_path

        self._repo: Repo | None = None
        self._commit: Commit | None = None
        self._tree: Tree | None = None

        if repository_path:
            self.open(repository_path)

    def prepare_repository(
        self,
        repo_url: str,
        clone_path: str,
    ):

        path = Path(clone_path)

        #
        # First clone
        #

        if not path.exists():

            print("[Git] Repository not found. Cloning...")

            self.clone_and_open(
                repo_url=repo_url,
                clone_path=clone_path,
            )

            return

        #
        # Existing repository
        #

        try:

            self.open(
                clone_path,
            )

            print("[Git] Existing repository found. Pulling latest changes...")

            self.pull()

            return

        #
        # Repository is corrupted
        #

        except Exception as exc:

            print(
                "[Git] Broken repository detected:",
                exc,
            )

        #
        # Release GitPython resources
        #

        try:

            self.close()

        except Exception:
            pass

        gc.collect()

        #
        # Windows sometimes needs a moment to release handles
        #

        time.sleep(0.5)

        #
        # Delete corrupted repository
        #

        print("[Git] Deleting corrupted repository...")

        shutil.rmtree(
            path,
            ignore_errors=False,
        )

        print("[Git] Repository deleted.")

        #
        # Fresh clone
        #

        self.clone_and_open(
            repo_url=repo_url,
            clone_path=clone_path,
        )

    # ----------------------------------------------------
    # Repository Path
    # ----------------------------------------------------

    def repository_directory_name(
        self,
        repo_url: str,
    ) -> str:

        parsed = urlparse(repo_url)

        parts = parsed.path.strip("/").split("/")

        if len(parts) < 2:
            raise ValueError(
                "Invalid GitHub repository URL"
            )

        owner = parts[0]

        repo = parts[1]

        if repo.endswith(".git"):
            repo = repo[:-4]

        return f"{owner}_{repo}"

    def clone_path(
        self,
        user_id: str,
        repo_url: str,
    ) -> str:

        return str(
            Path(settings.repo_dir)
            / user_id
            / self.repository_directory_name(
                repo_url
            )
        )

    def ensure_parent_directory(
        self,
        clone_path: str,
    ):

        Path(clone_path).parent.mkdir(
            parents=True,
            exist_ok=True,
        )

    # ----------------------------------------------------
    # Clone
    # ----------------------------------------------------

    def clone(
        self,
        repo_url: str,
        clone_path: str,
    ):

        Repo.clone_from(
            repo_url,
            clone_path,
        )

    def clone_and_open(
        self,
        repo_url: str,
        clone_path: str,
    ):

        self.ensure_parent_directory(
            clone_path
        )

        self.clone(
            repo_url,
            clone_path,
        )

        self.open(
            clone_path
        )

    # ----------------------------------------------------
    # Open Repository
    # ----------------------------------------------------

    def open(
        self,
        repository_path: str,
    ):

        self.repository_path = repository_path

        self._repo = Repo(
            repository_path
        )

        self._refresh()

    def _refresh(
        self,
    ):

        self._commit = (
            self.repo.head.commit
        )

        self._tree = (
            self.commit.tree
        )

    @property
    def repo(self):

        if self._repo is None:
            raise RuntimeError(
                "Repository is not opened."
            )

        return self._repo

    @property
    def commit(self):

        if self._commit is None:
            raise RuntimeError(
                "Repository is not opened."
            )

        return self._commit

    @property
    def tree(self):

        if self._tree is None:
            raise RuntimeError(
                "Repository is not opened."
            )

        return self._tree

    # ----------------------------------------------------
    # Git Operations
    # ----------------------------------------------------

    def fetch(self):

        self.repo.remotes.origin.fetch()

    def pull(self):

        self.repo.remotes.origin.pull()

        self._refresh()

    def latest_commit_sha(
        self,
    ) -> str:

        return self.commit.hexsha

    def remote_commit_sha(
        self,
    ) -> str:

        branch = (
            self.repo.active_branch.name
        )

        return (
            self.repo.refs[
                f"origin/{branch}"
            ]
            .commit
            .hexsha
        )

    def has_new_commit(
        self,
        stored_commit_sha: str,
    ) -> bool:

        self.fetch()

        return (
            self.remote_commit_sha()
            != stored_commit_sha
        )

    # ----------------------------------------------------
    # Incremental Changes
    # ----------------------------------------------------

    def changed_files(
        self,
        old_commit_sha: str,
        new_commit_sha: str,
    ) -> list[GitFileChange]:

        old_commit = self.repo.commit(
            old_commit_sha
        )

        new_commit = self.repo.commit(
            new_commit_sha
        )

        changes: list[
            GitFileChange
        ] = []

        for diff in old_commit.diff(
            new_commit,
            rename_find=True,
        ):

            change = GitChangeType(
                diff.change_type.upper()
            )

            changes.append(

                GitFileChange(

                    change_type=change,

                    old_path=diff.a_path,

                    new_path=diff.b_path,

                )

            )

        return changes

    # ----------------------------------------------------
    # Repository Metadata
    # ----------------------------------------------------

    def tracked_files(
        self,
    ) -> list[str]:

        return self.repo.git.ls_files().splitlines()

    # ----------------------------------------------------
    # File Operations
    # ----------------------------------------------------

    def blob(
        self,
        relative_path: str,
    ) -> Blob:

        return self.tree / relative_path

    def blob_sha(
        self,
        relative_path: str,
    ) -> str:

        return self.blob(
            relative_path
        ).hexsha

    def file_size(
        self,
        relative_path: str,
    ) -> int:

        return self.blob(
            relative_path
        ).size

    def file_exists(
        self,
        relative_path: str,
    ) -> bool:

        try:

            self.blob(
                relative_path
            )

            return True

        except KeyError:

            return False

    def read_file(
        self,
        relative_path: str,
    ) -> str:

        return (
            self.blob(
                relative_path
            )
            .data_stream
            .read()
            .decode(
                "utf-8",
                errors="ignore",
            )
        )

    def absolute_path(
        self,
        relative_path: str,
    ) -> str:

        return str(
            Path(
                self.repo.working_tree_dir
            )
            / relative_path
        )

    def source_file(
        self,
        relative_path: str,
    ) -> dict:

        if not self.file_exists(
            relative_path,
        ):
            raise FileNotFoundError(
                relative_path,
            )

        return {

            "relative_path":
                relative_path,

            "blob_sha":
                self.blob_sha(
                    relative_path,
                ),

            "content":
                self.read_file(
                    relative_path,
                ),

            "size_bytes":
                self.file_size(
                    relative_path,
                ),

            "absolute_path":
                self.absolute_path(
                    relative_path,
                ),
        }

    # ----------------------------------------------------
    # Source Files
    # ----------------------------------------------------

    def iter_source_files(
        self,
        extensions: set[str],
    ) -> Iterator[dict]:

        for relative_path in self.tracked_files():

            if (
                Path(
                    relative_path
                ).suffix.lower()
                not in extensions
            ):
                continue

            yield {

                "relative_path":
                    relative_path,

                "blob_sha":
                    self.blob_sha(
                        relative_path
                    ),

                "content":
                    self.read_file(
                        relative_path
                    ),

                "size_bytes":
                    self.file_size(
                        relative_path
                    ),

                "absolute_path":
                    self.absolute_path(
                        relative_path
                    ),
            }

    def _build_source_file(
        self,
        relative_path: str,
    ) -> dict:

        return {

            "relative_path":
                relative_path,

            "blob_sha":
                self.blob_sha(
                    relative_path,
                ),

            "content":
                self.read_file(
                    relative_path,
                ),

            "size_bytes":
                self.file_size(
                    relative_path,
                ),

            "absolute_path":
                self.absolute_path(
                    relative_path,
                ),
        }

    # ----------------------------------------------------
    # Delete Clone
    # ----------------------------------------------------
    
    def close(self):

        if getattr(self, "_repo", None):

            self._repo.close()

        self._repo = None
        self._commit = None
        self._tree = None
        
    def delete_clone(
        self,
        clone_path: str,
    ):

        self.close()

        gc.collect()

        time.sleep(0.2)

        shutil.rmtree(
            clone_path,
            ignore_errors=False,
        )


    # ----------------------------------------------------
    # PR Methods
    # ----------------------------------------------------
        
    def current_branch(
        self,
    ) -> str:

        return self.repo.active_branch.name

    def branch_exists(
        self,
        branch: str,
    ) -> bool:

        return any(
            head.name == branch
            for head in self.repo.heads
        )

    def checkout(
        self,
        branch: str,
    ):

        if not self.branch_exists(branch):

            raise ValueError(
                f"Unknown branch '{branch}'."
            )

        self.repo.git.checkout(branch)

        self._refresh()


    def create_branch(
        self,
        branch: str,
    ):

        #
        # Already exists
        #

        if self.branch_exists(branch):

            raise ValueError(
                f"Branch '{branch}' already exists."
            )

        self.repo.git.checkout(
            "-b",
            branch,
        )

        self._refresh()

    def has_changes(
        self,
    ) -> bool:

        return self.repo.is_dirty(
            untracked_files=True,
        )

    def status(
        self,
    ) -> str:

        return self.repo.git.status(
            "--short",
        )

    def add_all(
        self,
    ):

        self.repo.git.add(
            "--all",
        )

    def create_commit(
        self,
        message: str,
    ):

        self.repo.index.commit(
            message,
        )

        self._refresh()

    def commit_all(
        self,
        message: str,
    ) -> bool:

        self.add_all()

        if not self.has_changes():

            return False

        self.create_commit(
            message,
        )

        return True

    def push(
        self,
        branch: str,
    ):

        if (
            self.repo.active_branch.tracking_branch()
            is None
        ):

            self.repo.git.push(
                "--set-upstream",
                "origin",
                branch,
            )

        else:

            self.repo.git.push(
                "origin",
                branch,
            )

    def latest_commit_message(
        self,
    ) -> str:

        return self.commit.message.strip()

    def working_tree_changes(
        self,
    ) -> list[str]:

        return (
            self.repo.git.status(
                "--porcelain"
            )
            .splitlines()
        )

    def untracked_files(
        self,
    ) -> list[str]:

        return list(
            self.repo.untracked_files
        )

    def delete_branch(
        self,
        branch: str,
    ):

        if self.current_branch() == branch:
            raise ValueError(
                "Cannot delete checked out branch."
            )

        self.repo.git.branch(
            "-D",
            branch,
        )