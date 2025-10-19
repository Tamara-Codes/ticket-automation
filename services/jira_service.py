"""
Jira Service
Creates and manages Jira tickets.
"""

import os
import logging
from typing import Optional, Dict, Any
from dataclasses import dataclass
from jira import JIRA
from jira.exceptions import JIRAError

logger = logging.getLogger(__name__)


@dataclass
class JiraTicket:
    """Represents a created Jira ticket."""
    key: str        # e.g., "STU-123"
    id: str         # Jira internal ID
    url: str        # Full URL to ticket


class JiraService:
    """Service for interacting with Jira API."""

    def __init__(
        self,
        jira_url: Optional[str] = None,
        jira_email: Optional[str] = None,
        jira_token: Optional[str] = None
    ):
        """
        Initialize Jira service.

        Args:
            jira_url: Jira instance URL (defaults to JIRA_URL env var)
            jira_email: Jira account email (defaults to JIRA_EMAIL env var)
            jira_token: Jira API token (defaults to JIRA_API_TOKEN env var)
        """
        self.jira_url = jira_url or os.getenv('JIRA_URL')
        self.jira_email = jira_email or os.getenv('JIRA_EMAIL')
        self.jira_token = jira_token or os.getenv('JIRA_API_TOKEN')

        if not all([self.jira_url, self.jira_email, self.jira_token]):
            raise ValueError(
                "Missing Jira credentials. Set JIRA_URL, JIRA_EMAIL, and JIRA_API_TOKEN"
            )

        # Remove trailing slash from URL
        self.jira_url = self.jira_url.rstrip('/')

        # Initialize Jira client
        try:
            self.client = JIRA(
                server=self.jira_url,
                basic_auth=(self.jira_email, self.jira_token)
            )
            logger.info(f"Connected to Jira: {self.jira_url}")
        except Exception as e:
            logger.error(f"Failed to connect to Jira: {str(e)}")
            raise

    def create_ticket(
        self,
        project: str,
        issue_type: str,
        summary: str,
        description: str,
        priority: str = "Medium"
    ) -> JiraTicket:
        """
        Create a Jira ticket.

        Args:
            project: Jira project key (e.g., "STU")
            issue_type: Jira issue type ("Bug", "Story", "Task")
            summary: Ticket title/summary
            description: Full description (markdown is converted)
            priority: Priority level ("Critical", "High", "Medium", "Low")

        Returns:
            JiraTicket object with key, id, and url

        Raises:
            JIRAError: If ticket creation fails
        """
        logger.info(f"Creating {issue_type} ticket in project {project}")

        try:
            # Convert markdown to Jira format (basic conversion)
            jira_description = self._markdown_to_jira(description)

            # Create issue (start with required fields only)
            issue_dict = {
                'project': {'key': project},
                'summary': summary,
                'description': jira_description,
                'issuetype': {'name': issue_type}
            }

            # Try to add priority if it's supported by the project
            # Some Jira projects don't have priority field enabled
            if priority:
                priority_map = {
                    'Critical': 'Highest',
                    'High': 'High',
                    'Medium': 'Medium',
                    'Low': 'Low'
                }
                jira_priority = priority_map.get(priority, 'Medium')
                issue_dict['priority'] = {'name': jira_priority}

            try:
                new_issue = self.client.create_issue(fields=issue_dict)
            except JIRAError as e:
                # If priority field is not supported, try without it
                if 'priority' in str(e.text).lower() and 'priority' in issue_dict:
                    logger.warning(f"Priority field not supported in project {project}, retrying without priority")
                    del issue_dict['priority']
                    new_issue = self.client.create_issue(fields=issue_dict)
                else:
                    raise

            ticket = JiraTicket(
                key=new_issue.key,
                id=new_issue.id,
                url=f"{self.jira_url}/browse/{new_issue.key}"
            )

            logger.info(f"Created Jira ticket: {ticket.key} - {ticket.url}")
            return ticket

        except JIRAError as e:
            logger.error(f"Jira API error: {e.status_code} - {e.text}")
            raise Exception(f"Failed to create Jira ticket: {e.text}")
        except Exception as e:
            logger.error(f"Failed to create Jira ticket: {str(e)}", exc_info=True)
            raise

    def add_remote_link(
        self,
        ticket_key: str,
        url: str,
        title: str
    ) -> None:
        """
        Add a remote link to a Jira ticket (e.g., link to GitHub issue).

        Args:
            ticket_key: Jira ticket key (e.g., "STU-123")
            url: URL to link to
            title: Display title for the link

        Raises:
            JIRAError: If adding link fails
        """
        logger.info(f"Adding remote link to {ticket_key}: {url}")

        try:
            self.client.add_remote_link(
                issue=ticket_key,
                destination={
                    'url': url,
                    'title': title
                }
            )
            logger.info(f"Successfully added remote link to {ticket_key}")
        except JIRAError as e:
            logger.error(f"Failed to add remote link: {e.status_code} - {e.text}")
            # Don't raise - linking is not critical
            logger.warning(f"Continuing despite remote link failure")
        except Exception as e:
            logger.error(f"Failed to add remote link: {str(e)}")
            # Don't raise - linking is not critical
            logger.warning(f"Continuing despite remote link failure")

    def get_ticket(self, ticket_key: str) -> Optional[Dict[str, Any]]:
        """
        Get ticket information.

        Args:
            ticket_key: Jira ticket key (e.g., "STU-123")

        Returns:
            Dictionary with ticket information or None if not found
        """
        try:
            issue = self.client.issue(ticket_key)
            return {
                'key': issue.key,
                'id': issue.id,
                'summary': issue.fields.summary,
                'status': issue.fields.status.name,
                'url': f"{self.jira_url}/browse/{issue.key}"
            }
        except JIRAError as e:
            logger.error(f"Failed to get ticket {ticket_key}: {e.text}")
            return None
        except Exception as e:
            logger.error(f"Failed to get ticket {ticket_key}: {str(e)}")
            return None

    def _markdown_to_jira(self, markdown: str) -> str:
        """
        Convert markdown to Jira wiki markup (basic conversion).

        Args:
            markdown: Markdown text

        Returns:
            Jira wiki markup text
        """
        # Basic conversions
        jira_text = markdown

        # Headers (## Header -> h2. Header)
        import re
        jira_text = re.sub(r'^### (.+)$', r'h3. \1', jira_text, flags=re.MULTILINE)
        jira_text = re.sub(r'^## (.+)$', r'h2. \1', jira_text, flags=re.MULTILINE)
        jira_text = re.sub(r'^# (.+)$', r'h1. \1', jira_text, flags=re.MULTILINE)

        # Bold (**text** -> *text*)
        jira_text = re.sub(r'\*\*(.+?)\*\*', r'*\1*', jira_text)

        # Italic (*text* -> _text_)
        jira_text = re.sub(r'(?<!\*)\*([^\*]+?)\*(?!\*)', r'_\1_', jira_text)

        # Code blocks (```code``` -> {code}code{code})
        jira_text = re.sub(r'```(.+?)```', r'{code}\1{code}', jira_text, flags=re.DOTALL)

        # Inline code (`code` -> {{code}})
        jira_text = re.sub(r'`(.+?)`', r'{{\1}}', jira_text)

        # Unordered lists (- item -> * item)
        jira_text = re.sub(r'^- ', r'* ', jira_text, flags=re.MULTILINE)

        # Checkboxes (- [ ] -> * [ ])
        # Jira doesn't have native checkboxes, keep as-is

        # Links ([text](url) -> [text|url])
        jira_text = re.sub(r'\[([^\]]+)\]\(([^\)]+)\)', r'[\1|\2]', jira_text)

        return jira_text


# Global instance
_jira_service = None


def get_jira_service() -> JiraService:
    """Get the global JiraService instance."""
    global _jira_service
    if _jira_service is None:
        _jira_service = JiraService()
    return _jira_service


def create_jira_ticket(
    project: str,
    issue_type: str,
    summary: str,
    description: str,
    priority: str = "Medium"
) -> JiraTicket:
    """
    Convenience function to create a Jira ticket.

    Args:
        project: Jira project key
        issue_type: Issue type
        summary: Ticket summary
        description: Ticket description
        priority: Priority level

    Returns:
        JiraTicket object
    """
    service = get_jira_service()
    return service.create_ticket(project, issue_type, summary, description, priority)
