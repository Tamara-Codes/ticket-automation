"""
GitHub Service
Creates GitHub issues and branches.
"""

import os
import logging
from typing import Optional, List
from dataclasses import dataclass
from github import Github, GithubException
from github.Repository import Repository

logger = logging.getLogger(__name__)


@dataclass
class GitHubIssue:
    """Represents a created GitHub issue."""
    number: int         # Issue number
    url: str            # API URL
    html_url: str       # Browser URL


@dataclass
class GitHubBranch:
    """Represents a created GitHub branch."""
    name: str           # Branch name
    ref: str            # Full ref (refs/heads/branch-name)
    sha: str            # Commit SHA


class GitHubService:
    """Service for interacting with GitHub API."""

    def __init__(self, github_token: Optional[str] = None):
        """
        Initialize GitHub service.

        Args:
            github_token: GitHub personal access token (defaults to GITHUB_TOKEN env var)
        """
        self.github_token = github_token or os.getenv('GITHUB_TOKEN')
        if not self.github_token:
            raise ValueError("GITHUB_TOKEN not found in environment variables")

        # Initialize GitHub client
        try:
            self.client = Github(self.github_token)
            # Test authentication
            user = self.client.get_user()
            logger.info(f"Connected to GitHub as: {user.login}")
        except Exception as e:
            logger.error(f"Failed to connect to GitHub: {str(e)}")
            raise

    def create_issue(
        self,
        owner: str,
        repo: str,
        title: str,
        body: str,
        labels: Optional[List[str]] = None
    ) -> GitHubIssue:
        """
        Create a GitHub issue.

        Args:
            owner: Repository owner (user or organization)
            repo: Repository name
            title: Issue title
            body: Issue description (markdown)
            labels: List of label names to apply

        Returns:
            GitHubIssue object

        Raises:
            Exception: If issue creation fails
        """
        logger.info(f"Creating issue in {owner}/{repo}: {title}")

        try:
            repository = self.client.get_repo(f"{owner}/{repo}")

            # Create labels if they don't exist
            if labels:
                self._ensure_labels_exist(repository, labels)

            # Create issue
            issue = repository.create_issue(
                title=title,
                body=body,
                labels=labels or []
            )

            github_issue = GitHubIssue(
                number=issue.number,
                url=issue.url,
                html_url=issue.html_url
            )

            logger.info(f"Created GitHub issue #{github_issue.number}: {github_issue.html_url}")
            return github_issue

        except GithubException as e:
            logger.error(f"GitHub API error: {e.status} - {e.data}")
            raise Exception(f"Failed to create GitHub issue: {e.data.get('message', str(e))}")
        except Exception as e:
            logger.error(f"Failed to create GitHub issue: {str(e)}", exc_info=True)
            raise

    def create_branch(
        self,
        owner: str,
        repo: str,
        branch_name: str,
        from_branch: str = "main"
    ) -> GitHubBranch:
        """
        Create a new branch from an existing branch.

        Args:
            owner: Repository owner
            repo: Repository name
            branch_name: Name for the new branch
            from_branch: Source branch to branch from (default: "main")

        Returns:
            GitHubBranch object

        Raises:
            Exception: If branch creation fails
        """
        logger.info(f"Creating branch '{branch_name}' from '{from_branch}' in {owner}/{repo}")

        try:
            repository = self.client.get_repo(f"{owner}/{repo}")

            # Get the SHA of the source branch
            source_branch = repository.get_branch(from_branch)
            source_sha = source_branch.commit.sha

            # Create new branch
            ref = f"refs/heads/{branch_name}"
            new_ref = repository.create_git_ref(ref=ref, sha=source_sha)

            github_branch = GitHubBranch(
                name=branch_name,
                ref=new_ref.ref,
                sha=source_sha
            )

            logger.info(f"Created branch: {github_branch.name}")
            return github_branch

        except GithubException as e:
            if e.status == 422 and 'already exists' in str(e.data):
                # Branch already exists
                logger.warning(f"Branch '{branch_name}' already exists")
                # Return existing branch info
                try:
                    existing_branch = repository.get_branch(branch_name)
                    return GitHubBranch(
                        name=branch_name,
                        ref=f"refs/heads/{branch_name}",
                        sha=existing_branch.commit.sha
                    )
                except:
                    raise Exception(f"Branch '{branch_name}' already exists")
            else:
                logger.error(f"GitHub API error: {e.status} - {e.data}")
                raise Exception(f"Failed to create branch: {e.data.get('message', str(e))}")
        except Exception as e:
            logger.error(f"Failed to create branch: {str(e)}", exc_info=True)
            raise

    def get_default_branch(self, owner: str, repo: str) -> str:
        """
        Get the repository's default branch name.

        Args:
            owner: Repository owner
            repo: Repository name

        Returns:
            Default branch name (e.g., "main" or "master")
        """
        try:
            repository = self.client.get_repo(f"{owner}/{repo}")
            return repository.default_branch
        except Exception as e:
            logger.error(f"Failed to get default branch: {str(e)}")
            # Return common default
            return "main"

    def _ensure_labels_exist(self, repository: Repository, label_names: List[str]) -> None:
        """
        Ensure labels exist in the repository, create if they don't.

        Args:
            repository: GitHub repository object
            label_names: List of label names to ensure exist
        """
        try:
            # Get existing labels
            existing_labels = {label.name: label for label in repository.get_labels()}

            # Create missing labels
            for label_name in label_names:
                if label_name not in existing_labels:
                    logger.info(f"Creating label: {label_name}")
                    # Create with default color
                    repository.create_label(
                        name=label_name,
                        color=self._get_default_label_color(label_name)
                    )
        except Exception as e:
            # Don't fail if label creation fails
            logger.warning(f"Failed to ensure labels exist: {str(e)}")

    def _get_default_label_color(self, label_name: str) -> str:
        """
        Get default color for a label based on its name.

        Args:
            label_name: Label name

        Returns:
            Hex color code (without #)
        """
        color_map = {
            'bug': 'd73a4a',            # Red
            'feature': '0075ca',         # Blue
            'enhancement': 'a2eeef',     # Light blue
            'critical': 'b60205',        # Dark red
            'blocker': 'b60205',         # Dark red
            'needs-triage': 'fbca04',    # Yellow
            'task': '7057ff',            # Purple
        }
        return color_map.get(label_name.lower(), 'ededed')  # Default gray

    def get_file_content(
        self,
        owner: str,
        repo: str,
        file_path: str,
        branch: str = "main"
    ) -> Optional[str]:
        """
        Get content of a file from repository.

        Args:
            owner: Repository owner
            repo: Repository name
            file_path: Path to file (e.g., "CLAUDE.md" or "src/file.py")
            branch: Branch name

        Returns:
            File content as string, or None if not found
        """
        try:
            repository = self.client.get_repo(f"{owner}/{repo}")
            file_content = repository.get_contents(file_path, ref=branch)

            # Decode base64 content
            import base64
            content = base64.b64decode(file_content.content).decode('utf-8')
            logger.info(f"Retrieved {file_path} from {owner}/{repo}")
            return content
        except GithubException as e:
            if e.status == 404:
                logger.info(f"File {file_path} not found in {owner}/{repo}")
                return None
            logger.error(f"Error retrieving file: {e.data}")
            return None
        except Exception as e:
            logger.error(f"Failed to get file content: {str(e)}")
            return None

    def commit_file(
        self,
        owner: str,
        repo: str,
        branch: str,
        file_path: str,
        file_content: str,
        commit_message: str
    ) -> bool:
        """
        Commit a new file to a branch.

        Args:
            owner: Repository owner
            repo: Repository name
            branch: Branch name
            file_path: Path where to create file (e.g., "specs/bug-123.md")
            file_content: Content of the file
            commit_message: Commit message

        Returns:
            True if successful, False otherwise
        """
        logger.info(f"Committing {file_path} to {branch} in {owner}/{repo}")

        try:
            repository = self.client.get_repo(f"{owner}/{repo}")

            # Create or update file
            try:
                # Check if file exists
                repository.get_contents(file_path, ref=branch)
                logger.warning(f"File {file_path} already exists, skipping")
                return False
            except GithubException as e:
                if e.status == 404:
                    # File doesn't exist, create it
                    repository.create_file(
                        path=file_path,
                        message=commit_message,
                        content=file_content,
                        branch=branch
                    )
                    logger.info(f"Successfully committed {file_path}")
                    return True
                else:
                    raise

        except GithubException as e:
            logger.error(f"GitHub API error: {e.status} - {e.data}")
            return False
        except Exception as e:
            logger.error(f"Failed to commit file: {str(e)}", exc_info=True)
            return False


# Global instance
_github_service = None


def get_github_service() -> GitHubService:
    """Get the global GitHubService instance."""
    global _github_service
    if _github_service is None:
        _github_service = GitHubService()
    return _github_service


def create_github_issue(
    owner: str,
    repo: str,
    title: str,
    body: str,
    labels: Optional[List[str]] = None
) -> GitHubIssue:
    """
    Convenience function to create a GitHub issue.

    Args:
        owner: Repository owner
        repo: Repository name
        title: Issue title
        body: Issue body
        labels: List of labels

    Returns:
        GitHubIssue object
    """
    service = get_github_service()
    return service.create_issue(owner, repo, title, body, labels)


def create_github_branch(
    owner: str,
    repo: str,
    branch_name: str,
    from_branch: str = "main"
) -> GitHubBranch:
    """
    Convenience function to create a GitHub branch.

    Args:
        owner: Repository owner
        repo: Repository name
        branch_name: New branch name
        from_branch: Source branch

    Returns:
        GitHubBranch object
    """
    service = get_github_service()
    return service.create_branch(owner, repo, branch_name, from_branch)
