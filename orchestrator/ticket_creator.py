"""
Ticket Creator Orchestrator
Coordinates all services to create tickets across Jira, GitHub, and Slack.
"""

import logging
from typing import Dict, Any
from utils.config_loader import load_repo_config
from utils.validators import sanitize_branch_name
from services.claude_service import get_claude_service
from services.jira_service import get_jira_service
from services.github_service import get_github_service
from services.spec_generator_service import get_spec_generator

logger = logging.getLogger(__name__)


class TicketCreationError(Exception):
    """Raised when ticket creation fails."""
    pass


def create_ticket_workflow(
    repo_name: str,
    issue_type: str,
    description: str
) -> Dict[str, Any]:
    """
    Main workflow for creating tickets across all systems.

    This is the core orchestration function that:
    1. Validates configuration
    2. Generates detailed spec with Claude
    3. Creates Jira ticket (FIRST - to get ticket key)
    4. Creates GitHub issue (with Jira key in title)
    5. Creates GitHub branch
    6. Links GitHub issue back to Jira

    Args:
        repo_name: Repository name from config
        issue_type: Type of issue ("bug", "feature", "blocker", "task")
        description: Brief description from user

    Returns:
        Dictionary with all created resources:
        {
            'success': True,
            'jira_ticket': {'key': '...', 'url': '...'},
            'github_issue': {'number': ..., 'html_url': '...'},
            'branch': {'name': '...', 'ref': '...'},
            'spec': {'title': '...', 'description': '...', 'priority': '...'}
        }

    Raises:
        TicketCreationError: If workflow fails
    """
    logger.info(f"Starting ticket creation workflow: {issue_type} for {repo_name}")

    # Track what we've created for partial success handling
    results = {}

    try:
        # Step 1: Load and validate repo configuration
        logger.info("Step 1: Loading repo configuration")
        repo_config = load_repo_config(repo_name)
        if not repo_config:
            raise TicketCreationError(f"Repository '{repo_name}' not configured")

        # Step 2: Generate detailed spec with Claude
        logger.info("Step 2: Generating specification with Claude")
        claude_service = get_claude_service()
        spec = claude_service.generate_spec(
            issue_type=issue_type,
            description=description,
            repo_name=repo_name
        )
        results['spec'] = spec
        logger.info(f"Generated spec: {spec['title']}")

        # Step 3: Map issue type for Jira
        issue_type_map = {
            'bug': 'Bug',
            'feature': 'Story',
            'blocker': 'Bug',
            'task': 'Task'
        }
        jira_issue_type = issue_type_map.get(issue_type, 'Task')

        # Step 4: CREATE JIRA TICKET FIRST (most critical step!)
        logger.info("Step 3: Creating Jira ticket")
        jira_service = get_jira_service()
        jira_ticket = jira_service.create_ticket(
            project=repo_config.jira_project,
            issue_type=jira_issue_type,
            summary=spec['title'],
            description=spec['description'],
            priority=spec.get('priority', 'Medium')
        )

        results['jira_ticket'] = {
            'key': jira_ticket.key,
            'id': jira_ticket.id,
            'url': jira_ticket.url
        }
        logger.info(f"Created Jira ticket: {jira_ticket.key}")

        # Step 5: Create GitHub issue with Jira key in title
        logger.info("Step 4: Creating GitHub issue")
        github_service = get_github_service()

        github_title = f"[{jira_ticket.key}] {spec['title']}"
        github_body = (
            f"{spec['description']}\n\n"
            f"---\n"
            f"**Jira Ticket:** {jira_ticket.url}"
        )

        github_issue = github_service.create_issue(
            owner=repo_config.github_owner,
            repo=repo_config.github_repo,
            title=github_title,
            body=github_body,
            labels=None  # No labels - manage through Jira instead
        )

        results['github_issue'] = {
            'number': github_issue.number,
            'url': github_issue.url,
            'html_url': github_issue.html_url
        }
        logger.info(f"Created GitHub issue: #{github_issue.number}")

        # Step 6: Create GitHub branch
        logger.info("Step 5: Creating GitHub branch")

        # Create branch name from title (already short from Claude)
        branch_base = sanitize_branch_name(spec['title'])
        branch_name = f"{jira_ticket.key}-{branch_base}"

        try:
            github_branch = github_service.create_branch(
                owner=repo_config.github_owner,
                repo=repo_config.github_repo,
                branch_name=branch_name,
                from_branch=repo_config.default_branch
            )

            results['branch'] = {
                'name': github_branch.name,
                'ref': github_branch.ref,
                'sha': github_branch.sha
            }
            logger.info(f"Created branch: {github_branch.name}")

        except Exception as e:
            # Branch creation failure is not critical
            logger.warning(f"Failed to create branch: {str(e)}")
            results['branch'] = {
                'name': branch_name,
                'error': str(e)
            }

        # Step 7: Link GitHub issue back to Jira
        logger.info("Step 6: Linking GitHub issue to Jira ticket")
        try:
            jira_service.add_remote_link(
                ticket_key=jira_ticket.key,
                url=github_issue.html_url,
                title=f"GitHub Issue #{github_issue.number}"
            )
            logger.info("Successfully linked GitHub issue to Jira")
        except Exception as e:
            # Linking failure is not critical
            logger.warning(f"Failed to link GitHub to Jira: {str(e)}")

        # Step 8: Generate and commit implementation spec to branch
        logger.info("Step 7: Generating implementation spec")
        try:
            spec_generator = get_spec_generator()

            # Try to read CLAUDE.md from the repo for context
            claude_md_content = github_service.get_file_content(
                owner=repo_config.github_owner,
                repo=repo_config.github_repo,
                file_path="CLAUDE.md",
                branch=repo_config.default_branch
            )

            if not claude_md_content:
                # Try lowercase
                claude_md_content = github_service.get_file_content(
                    owner=repo_config.github_owner,
                    repo=repo_config.github_repo,
                    file_path="claude.md",
                    branch=repo_config.default_branch
                )

            # Generate implementation spec
            spec_file_path, spec_content = spec_generator.generate_implementation_spec(
                issue_type=issue_type,
                title=spec['title'],
                description=spec['description'],
                claude_md_content=claude_md_content,
                repo_name=repo_name
            )

            # Commit spec file to the new branch
            commit_success = github_service.commit_file(
                owner=repo_config.github_owner,
                repo=repo_config.github_repo,
                branch=branch_name,
                file_path=spec_file_path,
                file_content=spec_content,
                commit_message=f"Add implementation spec for {jira_ticket.key}\n\nGenerated by Ticket Automation"
            )

            if commit_success:
                results['spec_file'] = {
                    'path': spec_file_path,
                    'committed': True
                }
                logger.info(f"✅ Committed spec file: {spec_file_path}")
            else:
                results['spec_file'] = {
                    'path': spec_file_path,
                    'committed': False,
                    'error': 'Failed to commit'
                }
                logger.warning("Failed to commit spec file")

        except Exception as e:
            # Spec generation failure is not critical
            logger.warning(f"Failed to generate/commit spec file: {str(e)}")
            results['spec_file'] = {
                'committed': False,
                'error': str(e)
            }

        # Step 9: Mark as successful
        results['success'] = True
        logger.info("✅ Ticket creation workflow completed successfully")

        return results

    except Exception as e:
        # Log the error with full context
        logger.error(f"Ticket creation workflow failed: {str(e)}", exc_info=True)

        # Add error info to results
        results['success'] = False
        results['error'] = str(e)

        # Check if we have partial success
        if 'jira_ticket' in results or 'github_issue' in results:
            results['partial'] = True
            logger.warning(f"Partial success - some resources were created")

        # Re-raise as TicketCreationError
        raise TicketCreationError(str(e))


def get_workflow_status_message(results: Dict[str, Any]) -> str:
    """
    Generate a human-readable status message from workflow results.

    Args:
        results: Results dictionary from create_ticket_workflow

    Returns:
        Status message string
    """
    if results.get('success'):
        jira = results['jira_ticket']
        github = results['github_issue']
        branch = results.get('branch', {})

        message = (
            f"✅ Ticket created successfully!\n\n"
            f"Jira: {jira['key']} - {jira['url']}\n"
            f"GitHub Issue: #{github['number']} - {github['html_url']}\n"
        )

        if 'error' not in branch:
            message += f"Branch: {branch['name']}\n"
        else:
            message += f"Branch: ⚠️ Failed to create - {branch.get('error', 'Unknown error')}\n"

        return message
    else:
        error_msg = f"❌ Failed to create ticket: {results.get('error', 'Unknown error')}\n"

        if results.get('partial'):
            error_msg += "\n⚠️ Partial success - some resources were created:\n"
            if 'jira_ticket' in results:
                jira = results['jira_ticket']
                error_msg += f"✅ Jira: {jira['key']} - {jira['url']}\n"
            if 'github_issue' in results:
                github = results['github_issue']
                error_msg += f"✅ GitHub: #{github['number']} - {github['html_url']}\n"

        return error_msg
