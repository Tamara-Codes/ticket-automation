# Ticket Automation Workflow

A simple Flask app that automates ticket creation across Slack, Jira, and GitHub with AI-powered implementation specs.

## What It Does

This app turns a single Slack command into a complete, ready-to-work ticket with:
- ✅ Jira ticket with detailed description
- ✅ GitHub issue linked to Jira
- ✅ GitHub branch ready for development
- ✅ Implementation spec with step-by-step plan
- ✅ All committed to the branch automatically

**Before:** Manually create Jira ticket, GitHub issue, branch, and figure out implementation yourself
**After:** Type `/bug mosaic login broken` and everything is done in seconds

---

## The Workflow

```
User types in Slack:
/bug mosaic login button doesn't work on mobile

                    ↓

        Ticket Automation Runs:

Step 1: Claude AI generates detailed spec
        ├─ Analyzes the brief description
        ├─ Creates comprehensive bug report
        └─ Suggests priority and severity

Step 2: Create Jira ticket (STU-167)
        ├─ Uses Claude's detailed description
        ├─ Sets priority and type
        └─ Returns ticket key

Step 3: Create GitHub issue (#45)
        ├─ Title: [STU-167] Login button broken
        ├─ Body: Full description + Jira link
        └─ Returns issue number

Step 4: Create GitHub branch
        ├─ Name: STU-167-login-button
        └─ Branched from main

Step 5: Read CLAUDE.md from repo
        ├─ Gets project context
        ├─ Understands tech stack
        └─ Knows file structure

Step 6: Generate implementation spec
        ├─ Claude reads CLAUDE.md
        ├─ Creates detailed step-by-step plan
        ├─ Suggests files to modify
        ├─ Includes testing strategy
        └─ Adds validation commands

Step 7: Commit spec to branch
        ├─ Path: specs/03-bugs/_open/bug-login-button.md
        └─ Committed to STU-167-login-button branch

Step 8: Send Slack notification
        ├─ Jira ticket: [clickable link]
        ├─ GitHub issue: [clickable link]
        ├─ Branch: [clickable link]
        └─ Implementation spec: [clickable link]
```

---

## What Gets Created

### In Jira
```
Ticket: STU-167
Title: Mobile login button unresponsive on iOS and Android
Description: [Detailed description from Claude]
Priority: High
Type: Bug
```

### In GitHub
```
Issue: #45
Title: [STU-167] Mobile login button unresponsive on iOS and Android
Body: Full description + link back to Jira

Branch: STU-167-login-button
Status: Ready for development

File: specs/03-bugs/_open/bug-login-button.md
Contains:
  - Bug description
  - Steps to reproduce
  - Root cause analysis
  - Solution statement
  - Files to modify
  - Step-by-step tasks
  - Testing strategy
  - Validation commands
```

### In Slack
```
✅ Ticket Created Successfully!

Jira Ticket: STU-167
GitHub Issue: #45
Branch: STU-167-login-button
📋 Implementation Spec: specs/03-bugs/_open/bug-login-button.md

🤖 Created by Ticket Automation
```
All links are clickable and take you directly to each resource!

---

## Supported Commands

| Command | Type | Jira Type | Spec Folder |
|---------|------|-----------|-------------|
| `/bug` | Bug fix | Bug | `specs/03-bugs/_open/` |
| `/feature` | New feature | Story | `specs/02-features/_planning/` |



### Usage

```bash
/bug <repo> <description>
/feature <repo> <description>
```

**Examples:**
```bash
/bug mosaic login button doesn't work on mobile
/feature mosaic add dark mode toggle to settings
```

---

## Setup

### Prerequisites
- Python 3.12+
- Conda environment
- GitHub account with Personal Access Token
- Jira account with API token
- Slack workspace with app configured
- Anthropic API key (Claude)

### Environment Variables

Create `.env` file:
```bash
# Slack
SLACK_BOT_TOKEN=xoxb-your-token
SLACK_SIGNING_SECRET=your-secret

# Anthropic (Claude AI)
ANTHROPIC_API_KEY=sk-ant-api03-your-key

# GitHub
GITHUB_TOKEN=ghp_your_token

# Jira
JIRA_URL=https://your-company.atlassian.net
JIRA_EMAIL=your-email@company.com
JIRA_API_TOKEN=your-jira-token
```

### Repository Configuration

Edit `config/repos.yaml`:
```yaml
repos:
  mosaic:
    github_owner: YourGitHubUsername
    github_repo: mosaic
    jira_project: STU
    default_branch: main
    notify_channel: "#tickets"  
```

### Installation

```bash
# Create conda environment
conda create -n tickets python=3.12
conda activate tickets

# Install dependencies
pip install -r requirements.txt

# Run the app
python app.py
```

### Expose to Slack (Development)

In a separate terminal:
```bash
ngrok http 5000
```

Copy the ngrok URL (e.g., `https://abc123.ngrok.io`) and configure it in your Slack app settings:
- **Request URL:** `https://abc123.ngrok.io/slack/commands`

---

## How It Works (Technical)

### Architecture

```
Slack Command
    ↓
Flask Webhook Handler (app.py)
    ↓
Slack Handler (handlers/slack_handler.py)
    ├─ Validates command
    ├─ Returns immediate response (<3 seconds)
    └─ Starts background thread
            ↓
Ticket Creator Orchestrator (orchestrator/ticket_creator.py)
    ├─ Claude Service → Generate spec
    ├─ Jira Service → Create ticket
    ├─ GitHub Service → Create issue & branch
    ├─ Spec Generator → Read CLAUDE.md & generate detailed spec
    ├─ GitHub Service → Commit spec file
    └─ Slack Service → Send notification
```

### Key Files

```
automate_tickets/
├── app.py                          # Flask app entry point
├── config/
│   └── repos.yaml                  # Repository configuration
├── handlers/
│   └── slack_handler.py            # Slack command handler
├── orchestrator/
│   └── ticket_creator.py           # Main workflow orchestrator
├── services/
│   ├── claude_service.py           # Claude AI integration
│   ├── jira_service.py             # Jira API integration
│   ├── github_service.py           # GitHub API integration
│   ├── slack_service.py            # Slack API integration
│   └── spec_generator_service.py   # Implementation spec generation
└── utils/
    ├── config_loader.py            # Config file parser
    └── validators.py               # Input validation
```

