"""
Configuration loader for multi-repo settings.
Loads and validates repos.yaml configuration.
"""

import yaml
import os
from pathlib import Path
from typing import Dict, Any, Optional


class RepoConfig:
    """Configuration for a single repository."""

    def __init__(self, name: str, config: Dict[str, Any]):
        self.name = name
        self.github_owner = config['github_owner']
        self.github_repo = config['github_repo']
        self.jira_project = config['jira_project']
        self.default_branch = config.get('default_branch', 'main')
        self.labels = config.get('labels', {})
        self.auto_assign = config.get('auto_assign', False)
        self.notify_channel = config.get('notify_channel')

    @property
    def github_full_name(self) -> str:
        """Returns full GitHub repo name (owner/repo)."""
        return f"{self.github_owner}/{self.github_repo}"

    def get_labels(self, issue_type: str) -> list:
        """Get labels for a specific issue type."""
        return self.labels.get(issue_type, [])


class ConfigLoader:
    """Loads and manages multi-repo configuration."""

    def __init__(self, config_path: Optional[str] = None):
        if config_path is None:
            # Default to config/repos.yaml in the project root
            config_path = Path(__file__).parent.parent / 'config' / 'repos.yaml'

        self.config_path = Path(config_path)
        self.config = self._load_config()
        self.repos = self._parse_repos()
        self.global_settings = self.config.get('global', {})

    def _load_config(self) -> Dict[str, Any]:
        """Load YAML configuration file."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_path}")

        with open(self.config_path, 'r') as f:
            return yaml.safe_load(f)

    def _parse_repos(self) -> Dict[str, RepoConfig]:
        """Parse repository configurations."""
        repos = {}
        repo_configs = self.config.get('repos', {})

        for name, config in repo_configs.items():
            repos[name] = RepoConfig(name, config)

        return repos

    def get_repo(self, name: str) -> Optional[RepoConfig]:
        """Get configuration for a specific repository."""
        return self.repos.get(name)

    def list_repos(self) -> list:
        """List all configured repository names."""
        return list(self.repos.keys())

    def validate_repo(self, name: str) -> bool:
        """Check if a repository is configured."""
        return name in self.repos

    def get_issue_type_mapping(self, issue_type: str) -> str:
        """Get Jira issue type name from our internal type."""
        mappings = self.global_settings.get('issue_types', {})
        return mappings.get(issue_type, 'Task')

    def get_priority_mapping(self, priority: str) -> str:
        """Get Jira priority name from our internal priority."""
        mappings = self.global_settings.get('priority_map', {})
        return mappings.get(priority.lower(), 'Medium')


# Global config loader instance
_config_loader = None


def get_config() -> ConfigLoader:
    """Get the global ConfigLoader instance."""
    global _config_loader
    if _config_loader is None:
        _config_loader = ConfigLoader()
    return _config_loader


def load_repo_config(repo_name: str) -> Optional[RepoConfig]:
    """Convenience function to load a specific repo config."""
    config = get_config()
    return config.get_repo(repo_name)
