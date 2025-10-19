"""
Spec Generator Service
Generates implementation spec files for bugs/features and commits them to the branch.
"""

import os
import logging
from typing import Dict, Any, Optional
from datetime import date
from anthropic import Anthropic

logger = logging.getLogger(__name__)


class SpecGeneratorService:
    """Service for generating implementation spec files."""

    def __init__(self, api_key: Optional[str] = None):
        """Initialize spec generator service."""
        self.api_key = api_key or os.getenv('ANTHROPIC_API_KEY')
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY not found")

        self.client = Anthropic(api_key=self.api_key)
        self.model = "claude-3-5-sonnet-20241022"

    def generate_implementation_spec(
        self,
        issue_type: str,
        title: str,
        description: str,
        claude_md_content: Optional[str] = None,
        repo_name: str = "repository"
    ) -> tuple[str, str]:
        """
        Generate detailed implementation spec.

        Args:
            issue_type: "bug", "feature", "blocker", "task"
            title: Short title
            description: Detailed description from first Claude call
            claude_md_content: Content of CLAUDE.md from repo (if available)
            repo_name: Repository name for context

        Returns:
            Tuple of (file_path, file_content)
            - file_path: Where to save (e.g., "specs/03-bugs/_open/bug-login-button.md")
            - file_content: The markdown content
        """
        logger.info(f"Generating implementation spec for {issue_type}: {title}")

        try:
            # Build context from CLAUDE.md if available
            claude_context = ""
            if claude_md_content:
                claude_context = f"\n\n## Repository Context (from CLAUDE.md)\n\n{claude_md_content[:3000]}\n"

            # Select template based on issue type
            if issue_type in ['bug', 'blocker']:
                prompt = self._build_bug_spec_prompt(title, description, claude_context, repo_name)
                file_path = f"specs/03-bugs/_open/bug-{self._slugify(title)}.md"
            else:  # feature or task
                prompt = self._build_feature_spec_prompt(title, description, claude_context, repo_name)
                file_path = f"specs/02-features/_planning/feat-{self._slugify(title)}.md"

            # Call Claude to generate spec
            message = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            spec_content = message.content[0].text

            logger.info(f"Generated spec at {file_path}")
            return file_path, spec_content

        except Exception as e:
            logger.error(f"Failed to generate implementation spec: {str(e)}", exc_info=True)
            # Return a basic spec as fallback
            return self._create_fallback_spec(issue_type, title, description)

    def _build_bug_spec_prompt(self, title: str, description: str, claude_context: str, repo_name: str) -> str:
        """Build prompt for bug implementation spec."""
        today = date.today().isoformat()

        return f"""You are a senior engineer creating a detailed implementation plan to fix a bug.

Repository: {repo_name}
Bug Title: {title}
Bug Description:
{description}
{claude_context}

Create a COMPLETE, ACTIONABLE bug fix specification following this EXACT format:

```md
# Bug: {title}

**Severity**: <Critical | High | Medium | Low>
**Status**: open
**Created**: {today}

## Bug Description
<Describe symptoms, expected vs actual behavior from the bug description above>

## Steps to Reproduce
1. <step 1>
2. <step 2>
3. <step 3>
4. **Expected**: <what should happen>
5. **Actual**: <what actually happens>

## Problem Statement
<Clearly define the specific problem to solve>

## Root Cause Analysis
**Location**: `<file>:<line>` (best guess based on description)
**Function**: `<function_name>()` (best guess)

**Why it happens**:
<Explain the likely root cause based on the bug description>

**Evidence**:
<Based on bug description, what evidence suggests this is the issue>

## Solution Statement
<Describe the minimal, surgical fix approach>

## Relevant Files

### Files to Modify
- `<file1>:<line>` - <why this change is needed>
- `<file2>:<line>` - <why this change is needed>

### Files for Reference
- `<file>` - <context for understanding>

## Step by Step Tasks

**IMPORTANT**: Execute in order, top to bottom.

### Step 1: Fix Core Issue
- [ ] Modify `<file>` to <specific change>
- [ ] Add validation for <edge case>
- [ ] Update error handling

### Step 2: Add Regression Test
- [ ] Add test that reproduces the bug
- [ ] Verify test fails before fix
- [ ] Verify test passes after fix
- [ ] Add to appropriate test file

### Step 3: Validation
- [ ] Manually reproduce bug (should be fixed)
- [ ] Run full test suite
- [ ] Check for regressions
- [ ] Test edge cases

## Testing Strategy

### Regression Tests
- Test reproducing original bug
- Test edge cases: <list>

### Manual Testing
- [ ] Reproduce original bug - verify fixed
- [ ] Test happy path - verify no regression
- [ ] Test error scenarios

## Validation Commands
```bash
# Run tests (adjust for your project)
npm test
# or
uv run pytest tests/

# Type check
npm run type-check

# Lint
npm run lint

# Build
npm run build
```

## Impact Assessment

**Users affected**: <all users | specific group>
**Functionality broken**: <what doesn't work>
**Workaround**: <available workaround if any>

## Prevention

**Why this happened**:
<How bug was likely introduced>

**How to prevent similar bugs**:
- Add test coverage for <scenario>
- Improve validation for <input>
- Add monitoring for <metric>

## Notes
<Additional context, timeline, deployment notes>
```

**IMPORTANT**:
- Be specific about files, functions, and line numbers (use your best engineering judgment)
- Provide actionable steps a developer can follow
- Think through the fix carefully before writing
- Consider the repository context provided
"""

    def _build_feature_spec_prompt(self, title: str, description: str, claude_context: str, repo_name: str) -> str:
        """Build prompt for feature implementation spec."""
        today = date.today().isoformat()

        return f"""You are a senior engineer creating a detailed implementation plan for a new feature.

Repository: {repo_name}
Feature Title: {title}
Feature Description:
{description}
{claude_context}

Create a COMPLETE, ACTIONABLE feature specification following this EXACT format:

```md
# Feature: {title}

**Priority**: <High | Medium | Low>
**Complexity**: <High | Medium | Low>
**Estimate**: <X weeks/days>
**Status**: planning
**Created**: {today}

## Feature Description
<Describe the feature in detail, its purpose and value to users>

## User Story
**As a** <type of user>
**I want to** <action/goal>
**So that** <benefit/value>

## Problem Statement
<Clearly define the problem or opportunity this feature addresses>

## Solution Statement
<Describe the proposed solution approach and how it solves the problem>

## Relevant Files

### Existing Files to Modify
- `<file1>` - <why it's relevant, what will change>
- `<file2>` - <why it's relevant, what will change>

### New Files to Create
- `<new-file1>` - <purpose of this file>
- `<new-file2>` - <purpose of this file>

## Implementation Plan

### Phase 0: Foundation
<Foundational work before main feature>
- Database migrations (if needed)
- New models/types
- Shared utilities

### Phase 1: Core Implementation
<Main implementation work>
- Backend API endpoints
- Business logic
- Data access layer

### Phase 2: Integration
<Integration with existing functionality>
- Frontend components
- State management
- API integration

### Phase 3: Polish & Testing
<Refinements and validation>
- Error handling
- Edge cases
- Performance optimization

## Step by Step Tasks

**IMPORTANT**: Execute in order, top to bottom.

### Step 1: Foundation Task Group
- [ ] <specific task>
- [ ] <specific task>
- [ ] <specific task>

### Step 2: Core Implementation Task Group
- [ ] <specific task>
- [ ] <specific task>

### Step 3: Integration Task Group
- [ ] <specific task>
- [ ] <specific task>

### Step 4: Testing Task Group
- [ ] <specific task>
- [ ] <specific task>

### Final Step: Validation
- [ ] Run all validation commands
- [ ] Verify zero regressions
- [ ] Update documentation

## Testing Strategy

### Unit Tests
<What functions/methods need unit tests>

### Integration Tests
<What end-to-end workflows need testing>

### Edge Cases
<Edge cases to test>

## Acceptance Criteria

Feature is complete when:
- [ ] <specific, measurable criterion 1>
- [ ] <specific, measurable criterion 2>
- [ ] All tests pass
- [ ] Code reviewed
- [ ] Documentation updated

## Validation Commands

Execute every command to validate the feature works with zero regressions.

```bash
# Backend tests (adjust for your project)
uv run pytest tests/unit/ -v --tb=short

# Frontend tests
cd frontend && npm test

# Type check
npm run type-check

# Lint
npm run lint

# Build
npm run build
```

## Notes
<Additional notes, future considerations, context>
- New dependencies added: <list if any>
- Known limitations: <list if any>
- Future enhancements: <list if any>
```

**IMPORTANT**:
- Be specific about implementation details
- Provide actionable, ordered steps
- Consider the repository context provided
- Think through the architecture before writing
"""

    def _create_fallback_spec(self, issue_type: str, title: str, description: str) -> tuple[str, str]:
        """Create basic spec if Claude fails."""
        logger.warning("Using fallback spec")

        today = date.today().isoformat()

        if issue_type in ['bug', 'blocker']:
            file_path = f"specs/03-bugs/_open/bug-{self._slugify(title)}.md"
            content = f"""# Bug: {title}

**Severity**: Medium
**Status**: open
**Created**: {today}

## Bug Description
{description}

## Problem Statement
*To be analyzed by developer*

## Step by Step Tasks

### Step 1: Investigate
- [ ] Reproduce the bug
- [ ] Identify root cause
- [ ] Plan the fix

### Step 2: Implement Fix
- [ ] Implement changes
- [ ] Add tests
- [ ] Verify fix

## Notes
*This is a basic spec. Please update with detailed implementation plan.*
"""
        else:
            file_path = f"specs/02-features/_planning/feat-{self._slugify(title)}.md"
            content = f"""# Feature: {title}

**Priority**: Medium
**Complexity**: Medium
**Status**: planning
**Created**: {today}

## Feature Description
{description}

## Problem Statement
*To be analyzed by developer*

## Step by Step Tasks

### Step 1: Plan
- [ ] Research requirements
- [ ] Design solution
- [ ] Create detailed plan

### Step 2: Implement
- [ ] Implement backend changes
- [ ] Implement frontend changes
- [ ] Add tests

## Notes
*This is a basic spec. Please update with detailed implementation plan.*
"""

        return file_path, content

    def _slugify(self, text: str) -> str:
        """Convert text to slug for filename."""
        import re
        text = text.lower()
        text = re.sub(r'[^a-z0-9-]', '-', text)
        text = re.sub(r'-+', '-', text)
        text = text.strip('-')
        return text[:50]


# Global instance
_spec_generator = None


def get_spec_generator() -> SpecGeneratorService:
    """Get the global SpecGeneratorService instance."""
    global _spec_generator
    if _spec_generator is None:
        _spec_generator = SpecGeneratorService()
    return _spec_generator
