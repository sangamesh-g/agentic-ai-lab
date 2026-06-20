from pathlib import Path
from urllib.parse import urlparse

from core.config import settings


class GithubService:

    def get_repository_directory_name(
        self,
        repo_url: str,
    ) -> str:
        """
        https://github.com/langchain-ai/langchain
        ->
        langchain-ai_langchain
        """

        parsed = urlparse(repo_url)
        #urlparse making the magic....its path remove the domain url

        path_parts = parsed.path.strip("/").split("/")

        if len(path_parts) < 2:
            raise ValueError("Invalid GitHub repository URL")

        owner = path_parts[0]
        repo = path_parts[1]

        if repo.endswith(".git"):
            repo = repo[:-4]

        return f"{owner}_{repo}"

    def get_clone_path(
        self,
        user_id: str,
        repo_url: str,
    ) -> str:
        """
        {setting.repo_url}/user_123/langchain-ai_langchain
        """

        repository_directory = (
            self.get_repository_directory_name(
                repo_url
            )
        )

        clone_path = (
            Path(settings.repositories_path)
            / user_id
            / repository_directory
        )

        return str(clone_path)

    def ensure_parent_directory(
        self,
        clone_path: str,
    ) -> None:
        """
        Creates:

        storage/repositories/user_123
        """

        Path(clone_path).parent.mkdir(
            parents=True,
            exist_ok=True,
        )