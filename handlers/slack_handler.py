"""
Slack Command Handler
Processes Slack slash commands and triggers ticket creation workflow.
"""

import logging
import threading
from typing import Dict, Any
from utils.validators import validate_slack_command, ValidationError
from utils.config_loader import get_config
from orchestrator.ticket_creator import create_ticket_workflow, TicketCreationError
from services.slack_service import get_slack_service

logger = logging.getLogger(__name__)


def handle_slack_command(slack_data: Dict[str, Any]) -> Dict[str, str]:
    """
    Handle incoming Slack slash command.

    This function MUST return within 3 seconds to comply with Slack's timeout.
    Strategy:
    1. Validate input immediately
    2. Return "processing..." message
    3. Start background thread to process ticket creation
    4. Send final result via response_url when done

    Args:
        slack_data: Slack webhook payload containing:
            - command: The slash command (e.g., "/bug")
            - text: Command arguments
            - user_name: User who ran the command
            - response_url: URL to send delayed response

    Returns:
        Immediate response dictionary for Slack
    """
    logger.info(f"Received Slack command: {slack_data.get('command')} from {slack_data.get('user_name')}")

    # Extract data from Slack payload
    command = slack_data.get('command', '')
    text = slack_data.get('text', '').strip()
    user_name = slack_data.get('user_name', 'unknown')
    response_url = slack_data.get('response_url')

    # Immediate validation
    try:
        # Parse and validate command
        issue_type, repo_name, description = validate_slack_command(command, text)

        # Validate repo exists in config
        config = get_config()
        if not config.validate_repo(repo_name):
            available_repos = ', '.join([f'`{r}`' for r in config.list_repos()])
            return {
                'text': (
                    f'❌ Repository `{repo_name}` is not configured.\n\n'
                    f'Available repositories: {available_repos}'
                ),
                'response_type': 'ephemeral'
            }

        logger.info(f"Validated command: {issue_type} in {repo_name}")

    except ValidationError as e:
        logger.warning(f"Validation error: {str(e)}")
        return {
            'text': f'❌ {str(e)}',
            'response_type': 'ephemeral'
        }
    except Exception as e:
        logger.error(f"Unexpected error during validation: {str(e)}", exc_info=True)
        return {
            'text': f'❌ Unexpected error: {str(e)}',
            'response_type': 'ephemeral'
        }

    # Return immediate "processing" response
    immediate_response = {
        'text': (
            f'⏳ Creating {issue_type} ticket for `{repo_name}`...\n\n'
            f'_Description:_ {description[:100]}{"..." if len(description) > 100 else ""}\n\n'
            f'This may take a few seconds.'
        ),
        'response_type': 'ephemeral'
    }

    # Start background thread to process ticket creation
    thread = threading.Thread(
        target=_process_ticket_creation_async,
        args=(repo_name, issue_type, description, response_url, user_name),
        daemon=True
    )
    thread.start()
    logger.info(f"Started background thread for ticket creation")

    return immediate_response


def _process_ticket_creation_async(
    repo_name: str,
    issue_type: str,
    description: str,
    response_url: str,
    user_name: str
) -> None:
    """
    Process ticket creation in background thread and send result via response_url.

    Args:
        repo_name: Repository name
        issue_type: Issue type
        description: Issue description
        response_url: Slack response URL for delayed response
        user_name: User who initiated the command
    """
    logger.info(f"Processing ticket creation for {user_name}: {issue_type} in {repo_name}")

    try:
        # Create the ticket (this is the long-running operation)
        results = create_ticket_workflow(
            repo_name=repo_name,
            issue_type=issue_type,
            description=description
        )

        # Format success message
        slack_service = get_slack_service()
        message = slack_service.format_ticket_notification(
            jira_ticket=results['jira_ticket'],
            github_issue=results['github_issue'],
            branch_name=results.get('branch', {}).get('name', 'N/A'),
            spec_file=results.get('spec_file')
        )

        # Send success response
        slack_service.send_delayed_response(response_url, message)
        logger.info(f"✅ Successfully sent ticket creation notification to {user_name}")

        # NOTE: Channel notification disabled to avoid duplicate messages
        # If you want team-wide notifications, uncomment below and ensure
        # the user running the command is not in the notification channel

        # # Also post to repo's notification channel if configured
        # try:
        #     repo_config = get_config().get_repo(repo_name)
        #     if repo_config and repo_config.notify_channel:
        #         # Add user attribution
        #         message_with_user = message.copy()
        #         message_with_user['text'] = f"Ticket created by @{user_name}\n" + message['text']
        #
        #         slack_service.post_to_channel(
        #             channel=repo_config.notify_channel,
        #             text=message_with_user['text'],
        #             blocks=message.get('blocks')
        #         )
        #         logger.info(f"Posted notification to {repo_config.notify_channel}")
        # except Exception as e:
        #     # Don't fail if channel notification fails
        #     logger.warning(f"Failed to post to notification channel: {str(e)}")

    except TicketCreationError as e:
        logger.error(f"Ticket creation failed: {str(e)}")

        # Format error message
        slack_service = get_slack_service()
        error_message = slack_service.format_error_notification(
            error_message=str(e),
            partial_results=None  # Could extract from exception if needed
        )

        # Send error response
        try:
            slack_service.send_delayed_response(response_url, error_message)
            logger.info(f"Sent error notification to {user_name}")
        except Exception as send_error:
            logger.error(f"Failed to send error notification: {str(send_error)}")

    except Exception as e:
        logger.error(f"Unexpected error in ticket creation: {str(e)}", exc_info=True)

        # Send generic error message
        error_message = {
            'text': f'❌ An unexpected error occurred: {str(e)}',
            'response_type': 'ephemeral'
        }

        try:
            slack_service = get_slack_service()
            slack_service.send_delayed_response(response_url, error_message)
        except Exception as send_error:
            logger.error(f"Failed to send error notification: {str(send_error)}")
