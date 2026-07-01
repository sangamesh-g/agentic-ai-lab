from pathlib import Path

from git import Repo
from git.objects.tree import Tree
from git.objects.blob import Blob


class GitContext:

    def __init__(
        self,
        repo: Repo,
    ):

        self.repo = repo

        self.commit = repo.head.commit

        self.commit_sha = (
            self.commit.hexsha
        )

        self.tree: Tree = (
            self.commit.tree
        )

    def get_blob_sha(
        self,
        relative_path: str,
    ) -> str:

        blob: Blob = (
            self.tree / relative_path
        )

        return blob.hexsha

    def get_file_size(
        self,
        relative_path: str,
    ) -> int:

        blob: Blob = (
            self.tree / relative_path
        )

        return blob.size

    def file_exists(
        self,
        relative_path: str,
    ) -> bool:

        try:

            self.tree / relative_path

            return True

        except KeyError:

            return False

    def read_file(
        self,
        relative_path: str,
    ) -> str:

        blob: Blob = (
            self.tree / relative_path
        )

        return blob.data_stream.read().decode(
            "utf-8",
            errors="ignore",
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