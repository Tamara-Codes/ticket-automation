"""
Slack Service
Sends messages and notifications to Slack.
"""

import os
import logging
import requests
from typing import Optional, List, Dict, Any
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

logger = logging.getLogger(__name__)


class SlackService:
    """Service for interacting with Slack API."""

    def __init__(self, bot_token: Optional[str] = None):
        """
        Initialize Slack service.

        Args:
            bot_token: Slack bot token (defaults to SLACK_BOT_TOKEN env var)
        """
        self.bot_token = bot_token or os.getenv('SLACK_BOT_TOKEN')
        if not self.bot_token:
            raise ValueError("SLACK_BOT_TOKEN not found in environment variables")

        # Initialize Slack client
        try:
            self.client = WebClient(token=self.bot_token)
            # Test authentication
            auth_response = self.client.auth_test()
            logger.info(f"Connected to Slack workspace: {auth_response['team']}")
        except SlackApiError as e:
            logger.error(f"Failed to connect to Slack: {e.response['error']}")
            raise
        except Exception as e:
            logger.error(f"Failed to connect to Slack: {str(e)}")
            raise

    def send_immediate_response(
        self,
        response_text: str,
        response_type: str = "ephemeral"
    ) -> Dict[str, Any]:
        """
        Create immediate response for Slack command (must return within 3 seconds).

        Args:
            response_text: Message text
            response_type: "ephemeral" (only user sees) or "in_channel" (everyone sees)

        Returns:
            Response dictionary to return to Slack
        """
        return {
            "text": response_text,
            "response_type": response_type
        }

    def send_delayed_response(
        self,
        response_url: str,
        message: Dict[str, Any]
    ) -> None:
        """
        Send delayed response to Slack command using response_url.
        Can be called after the 3-second timeout.

        Args:
            response_url: Response URL from Slack command payload
            message: Message dictionary (text, blocks, etc.)

        Raises:
            Exception: If sending fails
        """
        logger.info(f"Sending delayed response to Slack")

        try:
            response = requests.post(
                response_url,
                json=message,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            response.raise_for_status()
            logger.info("Successfully sent delayed response")
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to send delayed response: {str(e)}")
            raise Exception(f"Failed to send Slack response: {str(e)}")

    def post_to_channel(
        self,
        channel: str,
        text: str,
        blocks: Optional[List[Dict[str, Any]]] = None
    ) -> None:
        """
        Post message to a Slack channel.

        Args:
            channel: Channel ID or name (e.g., "#dev-team" or "C123456")
            text: Message text (fallback text if blocks are used)
            blocks: Optional Block Kit blocks for rich formatting

        Raises:
            Exception: If posting fails
        """
        logger.info(f"Posting message to channel: {channel}")

        try:
            response = self.client.chat_postMessage(
                channel=channel,
                text=text,
                blocks=blocks
            )

            if response["ok"]:
                logger.info(f"Successfully posted to {channel}")
            else:
                raise Exception(f"Slack API returned ok=false")

        except SlackApiError as e:
            logger.error(f"Slack API error: {e.response['error']}")
            raise Exception(f"Failed to post to Slack: {e.response['error']}")
        except Exception as e:
            logger.error(f"Failed to post to Slack: {str(e)}")
            raise

    def format_ticket_notification(
        self,
        jira_ticket: Dict[str, str],
        github_issue: Dict[str, Any],
        branch_name: str,
        spec_file: Optional[Dict[str, Any]] = None,
        github_owner: Optional[str] = None,
        github_repo: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Format a rich notification message for ticket creation.

        Args:
            jira_ticket: Dict with 'key' and 'url'
            github_issue: Dict with 'number' and 'html_url'
            branch_name: Git branch name
            spec_file: Optional dict with 'path' and 'committed'
            github_owner: GitHub owner (extracted from URL if not provided)
            github_repo: GitHub repo (extracted from URL if not provided)

        Returns:
            Message dictionary with text and blocks
        """
        # Extract owner/repo from GitHub issue URL if not provided
        if not github_owner or not github_repo:
            # GitHub URL format: https://github.com/{owner}/{repo}/issues/{number}
            import re
            match = re.match(r'https://github\.com/([^/]+)/([^/]+)/issues/\d+', github_issue['html_url'])
            if match:
                github_owner = match.group(1)
                github_repo = match.group(2)

        # Build GitHub URLs
        branch_url = None
        spec_url = None
        if github_owner and github_repo:
            branch_url = f"https://github.com/{github_owner}/{github_repo}/tree/{branch_name}"
            if spec_file and spec_file.get('committed') and spec_file.get('path'):
                spec_url = f"https://github.com/{github_owner}/{github_repo}/blob/{branch_name}/{spec_file['path']}"

        # Simple text fallback
        text = (
            f"✅ Ticket created successfully!\n"
            f"Jira: {jira_ticket['key']}\n"
            f"GitHub: Issue #{github_issue['number']}\n"
            f"Branch: {branch_name}"
        )

        if spec_file and spec_file.get('committed'):
            text += f"\n📋 Spec: {spec_file['path']}"

        # Rich Block Kit formatting
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": "✅ Ticket Created Successfully!",
                    "emoji": True
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Jira Ticket:*\n<{jira_ticket['url']}|{jira_ticket['key']}>"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*GitHub Issue:*\n<{github_issue['html_url']}|#{github_issue['number']}>"
                    }
                ]
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Branch:*\n<{branch_url}|{branch_name}>" if branch_url else f"*Branch:*\n`{branch_name}`"
                    }
                ]
            }
        ]

        # Add spec file info if available
        if spec_file and spec_file.get('committed'):
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"📋 *Implementation Spec:* <{spec_url}|{spec_file['path']}>" if spec_url else f"📋 *Implementation Spec:* `{spec_file['path']}`"
                }
            })

        # Add footer
        blocks.append({
            "type": "divider"
        })
        blocks.append({
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": "🤖 Created by Ticket Automation"
                }
            ]
        })

        return {
            "text": text,
            "blocks": blocks,
            "response_type": "in_channel"  # Show to everyone
        }

    def format_error_notification(
        self,
        error_message: str,
        partial_results: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Format error notification message.

        Args:
            error_message: Error description
            partial_results: Optional dict with any resources that were created

        Returns:
            Message dictionary
        """
        text = f"❌ Error: {error_message}"

        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": "❌ Ticket Creation Failed",
                    "emoji": True
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Error:*\n{error_message}"
                }
            }
        ]

        # Add partial results if any
        if partial_results:
            fields = []
            if 'jira_ticket' in partial_results:
                jira = partial_results['jira_ticket']
                fields.append({
                    "type": "mrkdwn",
                    "text": f"*Jira:* <{jira['url']}|{jira['key']}> ✅"
                })
            if 'github_issue' in partial_results:
                gh = partial_results['github_issue']
                fields.append({
                    "type": "mrkdwn",
                    "text": f"*GitHub:* <{gh['html_url']}|#{gh['number']}> ✅"
                })

            if fields:
                blocks.append({
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "*Partial success:*"
                    },
                    "fields": fields
                })

        return {
            "text": text,
            "blocks": blocks,
            "response_type": "ephemeral"  # Only show to user
        }


# Global instance
_slack_service = None


def get_slack_service() -> SlackService:
    """Get the global SlackService instance."""
    global _slack_service
    if _slack_service is None:
        _slack_service = SlackService()
    return _slack_service


def send_slack_notification(
    channel: str,
    text: str,
    blocks: Optional[List[Dict[str, Any]]] = None
) -> None:
    """
    Convenience function to post to Slack channel.

    Args:
        channel: Channel name or ID
        text: Message text
        blocks: Optional blocks
    """
    service = get_slack_service()
    service.post_to_channel(channel, text, blocks)
