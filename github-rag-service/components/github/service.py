from domain.github.service import GitService

from components.github.schemas import (
    GitExecutionRequest,
    GitExecutionResult,
)


class GitExecutionService:

    def __init__(
        self,
    ):
        self.git = GitService()

    def execute(
        self,
        request: GitExecutionRequest,
    ) -> GitExecutionResult:

        self.git.open(repository_path=request.repository_url)

        #
        # Checkout existing branch
        #
        if self.git.branch_exists(
            request.branch,
        ):

            self.git.checkout(
                request.branch,
            )

        #
        # Create new branch
        #
        else:

            self.git.create_branch(
                request.branch,
            )

        changes_detected = (
            self.git.has_changes()
        )

        if not changes_detected:

            return GitExecutionResult(

                branch=request.branch,

                changes_detected=False,

                commit_created=False,

                pushed=False,

            )

        committed = self.git.commit_all(

            request.commit_message,

        )

        pushed = False

        if (
            committed
            and request.push
        ):

            self.git.push(
                request.branch,
            )

            pushed = True

        return GitExecutionResult(

            branch=request.branch,

            changes_detected=True,

            commit_created=committed,

            pushed=pushed,

            commit_sha=(
                self.git.latest_commit_sha()
                if committed
                else None
            ),

            commit_message=(
                self.git.latest_commit_message()
                if committed
                else None
            ),

        )