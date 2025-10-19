"""
Input validation utilities.
Validates user input from Slack commands and webhooks.
"""

import re
from typing import Tuple, Optional


class ValidationError(Exception):
    """Raised when input validation fails."""
    pass


def validate_slack_command(command: str, text: str) -> Tuple[str, str, str]:
    """
    Validate and parse Slack slash command.

    Expected format: /{command} <repo-name> <description>

    Args:
        command: The slash command (e.g., '/bug', '/feature')
        text: The command text after the slash command

    Returns:
        Tuple of (issue_type, repo_name, description)

    Raises:
        ValidationError: If the command format is invalid
    """
    # Extract issue type from command
    issue_type = command.lstrip('/').lower()
    if issue_type not in ['bug', 'feature', 'blocker', 'task']:
        raise ValidationError(f"Unknown command: {command}")

    # Parse text: first word is repo, rest is description
    parts = text.strip().split(maxsplit=1)

    if len(parts) < 2:
        raise ValidationError(
            f"Invalid format. Expected: `{command} <repo-name> <description>`\n"
            f"Example: `{command} web-app fix login timeout issue`"
        )

    repo_name = parts[0]
    description = parts[1]

    # Validate repo name format (alphanumeric, hyphens, underscores)
    if not re.match(r'^[a-zA-Z0-9_-]+$', repo_name):
        raise ValidationError(
            f"Invalid repository name: `{repo_name}`. "
            "Use only letters, numbers, hyphens, and underscores."
        )

    # Validate description is not empty
    if not description or len(description.strip()) < 5:
        raise ValidationError("Description must be at least 5 characters long.")

    return issue_type, repo_name, description


def validate_repo_exists(repo_name: str, available_repos: list) -> None:
    """
    Validate that a repository exists in configuration.

    Args:
        repo_name: The repository name to validate
        available_repos: List of available repository names

    Raises:
        ValidationError: If the repository is not configured
    """
    if repo_name not in available_repos:
        raise ValidationError(
            f"Repository `{repo_name}` is not configured.\n"
            f"Available repositories: {', '.join(available_repos)}"
        )


def sanitize_branch_name(text: str) -> str:
    """
    Sanitize text for use in Git branch names.

    Args:
        text: The text to sanitize

    Returns:
        Sanitized text suitable for branch names
    """
    # Convert to lowercase
    text = text.lower()

    # Replace spaces and special characters with hyphens
    text = re.sub(r'[^a-z0-9-]', '-', text)

    # Remove consecutive hyphens
    text = re.sub(r'-+', '-', text)

    # Remove leading/trailing hyphens
    text = text.strip('-')

    # Limit length to prevent overly long branch names
    return text[:60]


def format_jira_key(text: str) -> Optional[str]:
    """
    Extract Jira ticket key from text.

    Args:
        text: Text that may contain a Jira key (e.g., "PROJ-123")

    Returns:
        Jira key if found, None otherwise
    """
    match = re.search(r'([A-Z]+-\d+)', text)
    return match.group(1) if match else None
