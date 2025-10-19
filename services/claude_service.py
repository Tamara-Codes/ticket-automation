"""
Claude AI Service
Generates detailed specifications from brief descriptions using Claude API.
"""

import os
import json
import logging
from typing import Dict, Any, Optional
from anthropic import Anthropic

logger = logging.getLogger(__name__)


class ClaudeService:
    """Service for interacting with Claude API."""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Claude service.

        Args:
            api_key: Anthropic API key (defaults to ANTHROPIC_API_KEY env var)
        """
        self.api_key = api_key or os.getenv('ANTHROPIC_API_KEY')
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment variables")

        self.client = Anthropic(api_key=self.api_key)
        self.model = "claude-3-5-sonnet-20241022"

    def generate_spec(
        self,
        issue_type: str,
        description: str,
        repo_name: str
    ) -> Dict[str, Any]:
        """
        Generate detailed specification from brief description.

        Args:
            issue_type: Type of issue ("bug", "feature", "blocker", "task")
            description: Brief description from user
            repo_name: Repository name for context

        Returns:
            Dictionary containing:
                - title: Concise summary
                - description: Detailed markdown description
                - priority: Priority level
                - acceptance_criteria: List of criteria (for features)
        """
        logger.info(f"Generating spec for {issue_type} in {repo_name}")

        try:
            # Select appropriate prompt based on issue type
            if issue_type in ['bug', 'blocker']:
                prompt = self._build_bug_prompt(description, repo_name, issue_type)
            elif issue_type == 'feature':
                prompt = self._build_feature_prompt(description, repo_name)
            else:  # task
                prompt = self._build_task_prompt(description, repo_name)

            # Call Claude API
            message = self.client.messages.create(
                model=self.model,
                max_tokens=2048,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            # Parse response
            response_text = message.content[0].text
            spec = self._parse_response(response_text, issue_type)

            logger.info(f"Successfully generated spec: {spec['title']}")
            return spec

        except Exception as e:
            logger.error(f"Failed to generate spec: {str(e)}", exc_info=True)
            # Fallback to basic spec if Claude fails
            return self._create_fallback_spec(issue_type, description)

    def _build_bug_prompt(self, description: str, repo_name: str, issue_type: str) -> str:
        """Build prompt for bug reports."""
        priority_guidance = "Critical" if issue_type == "blocker" else "High"

        return f"""You are a technical product manager creating a detailed bug specification.

Repository: {repo_name}
Brief description: {description}
Type: {"Blocker (Critical)" if issue_type == "blocker" else "Bug"}

Create a detailed bug report with the following structure:

## Title
Create a very short, clear summary (1-5 words maximum). Use active voice. Be concise!

## Description
Provide a technical explanation of what is broken.

## Steps to Reproduce
List numbered steps to reproduce the issue:
1. First step
2. Second step
3. ...

## Expected Behavior
Describe what should happen.

## Actual Behavior
Describe what actually happens instead.

## Priority
Assess the priority as: Critical, High, Medium, or Low
{"(This appears to be a blocker, so likely Critical or High priority)" if issue_type == "blocker" else ""}

Return ONLY valid JSON in this exact format:
{{
  "title": "...",
  "description": "## Description\\n...\\n\\n## Steps to Reproduce\\n1. ...\\n\\n## Expected Behavior\\n...\\n\\n## Actual Behavior\\n...",
  "priority": "Critical|High|Medium|Low"
}}

Important:
- The description field should contain markdown formatting
- Use \\n for line breaks
- Do not include the title in the description
- Ensure valid JSON format"""

    def _build_feature_prompt(self, description: str, repo_name: str) -> str:
        """Build prompt for feature requests."""
        return f"""You are a technical product manager creating a detailed feature specification.

Repository: {repo_name}
Brief description: {description}

Create a detailed feature specification with the following structure:

## Title
Create a very short, clear summary (1-5 words maximum). Use active voice. Be concise!

## User Story
Write a user story: "As a [user type], I want [feature] so that [benefit]"

## Description
Provide detailed description of the feature and its purpose.

## Acceptance Criteria
List specific, testable acceptance criteria:
- [ ] Criterion 1
- [ ] Criterion 2
- [ ] Criterion 3

## Priority
Assess the priority as: High, Medium, or Low

Return ONLY valid JSON in this exact format:
{{
  "title": "...",
  "description": "## User Story\\n...\\n\\n## Description\\n...\\n\\n## Acceptance Criteria\\n- [ ] ...\\n- [ ] ...",
  "priority": "High|Medium|Low",
  "acceptance_criteria": ["Criterion 1", "Criterion 2", "Criterion 3"]
}}

Important:
- The description field should contain markdown formatting
- Use \\n for line breaks
- Do not include the title in the description
- Ensure valid JSON format"""

    def _build_task_prompt(self, description: str, repo_name: str) -> str:
        """Build prompt for general tasks."""
        return f"""You are a technical product manager creating a detailed task specification.

Repository: {repo_name}
Brief description: {description}

Create a detailed task specification with the following structure:

## Title
Create a very short, clear summary (1-5 words maximum). Use active voice. Be concise!

## Description
Provide detailed description of the task, including:
- What needs to be done
- Why it's needed
- Any relevant context

## Checklist
List specific steps or deliverables:
- [ ] Item 1
- [ ] Item 2
- [ ] Item 3

## Priority
Assess the priority as: High, Medium, or Low

Return ONLY valid JSON in this exact format:
{{
  "title": "...",
  "description": "## Description\\n...\\n\\n## Checklist\\n- [ ] ...\\n- [ ] ...",
  "priority": "High|Medium|Low"
}}

Important:
- The description field should contain markdown formatting
- Use \\n for line breaks
- Do not include the title in the description
- Ensure valid JSON format"""

    def _parse_response(self, response_text: str, issue_type: str) -> Dict[str, Any]:
        """
        Parse Claude's JSON response.

        Args:
            response_text: Raw response from Claude
            issue_type: Type of issue for fallback

        Returns:
            Parsed specification dictionary
        """
        try:
            # Try to find JSON in the response
            # Sometimes Claude adds explanation before/after the JSON
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1

            if start_idx >= 0 and end_idx > start_idx:
                json_str = response_text[start_idx:end_idx]
                spec = json.loads(json_str)

                # Validate required fields
                if 'title' not in spec or 'description' not in spec:
                    raise ValueError("Missing required fields in response")

                # Set defaults
                if 'priority' not in spec:
                    spec['priority'] = 'Medium'

                return spec
            else:
                raise ValueError("No JSON found in response")

        except Exception as e:
            logger.error(f"Failed to parse Claude response: {str(e)}")
            logger.debug(f"Response text: {response_text}")
            raise

    def _create_fallback_spec(
        self,
        issue_type: str,
        description: str
    ) -> Dict[str, Any]:
        """
        Create a basic specification as fallback when Claude API fails.

        Args:
            issue_type: Type of issue
            description: Original description

        Returns:
            Basic specification dictionary
        """
        logger.warning("Using fallback specification")

        # Capitalize first letter and limit length
        title = description[:80].strip()
        if not title[0].isupper():
            title = title.capitalize()

        return {
            'title': title,
            'description': f"## Description\n\n{description}\n\n*Note: This is a basic specification. Claude API was unavailable.*",
            'priority': 'High' if issue_type == 'blocker' else 'Medium'
        }


# Global instance
_claude_service = None


def get_claude_service() -> ClaudeService:
    """Get the global ClaudeService instance."""
    global _claude_service
    if _claude_service is None:
        _claude_service = ClaudeService()
    return _claude_service


def generate_ticket_spec(
    issue_type: str,
    description: str,
    repo_name: str
) -> Dict[str, Any]:
    """
    Convenience function to generate ticket specification.

    Args:
        issue_type: Type of issue ("bug", "feature", "blocker", "task")
        description: Brief description
        repo_name: Repository name

    Returns:
        Specification dictionary
    """
    service = get_claude_service()
    return service.generate_spec(issue_type, description, repo_name)
