from pathlib import Path
from typing import Iterator

from git import Repo
from git.objects.blob import Blob
from git.objects.commit import Commit
from git.objects.tree import Tree


class GitContext:

    def __init__(
        self,
        repository_path: str,
    ):

        self.repository_path = repository_path

        self.repo = Repo(
            repository_path
        )

        self.commit: Commit = (
            self.repo.head.commit
        )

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

    def tracked_files(self) -> list[str]:

        return self.repo.git.ls_files().splitlines()

    def iter_source_files(
        self,
        extensions: set[str],
    ) -> Iterator[dict]:

        for relative_path in self.repo.git.ls_files().splitlines():

            if (
                Path(relative_path)
                .suffix.lower()
                not in extensions
            ):
                continue

            yield {
                "relative_path": relative_path,
                "blob_sha": self.get_blob_sha(
                    relative_path
                ),
                "content": self.read_file(
                    relative_path
                ),
                "size_bytes": self.get_file_size(
                    relative_path
                ),
                "absolute_path": self.absolute_path(
                    relative_path
                ),
            }