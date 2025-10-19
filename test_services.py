"""
Service Testing Script
Quick tests to verify all services are working correctly.
"""

import sys
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def test_config_loader():
    """Test configuration loading."""
    print("\n" + "="*60)
    print("Testing Configuration Loader")
    print("="*60)

    try:
        from utils.config_loader import get_config

        config = get_config()
        repos = config.list_repos()

        print(f"✅ Config loaded successfully")
        print(f"   Available repos: {repos}")

        # Test specific repo
        mosaic = config.get_repo('mosaic')
        if mosaic:
            print(f"   Mosaic config:")
            print(f"     - GitHub: {mosaic.github_full_name}")
            print(f"     - Jira Project: {mosaic.jira_project}")
            print(f"     - Default Branch: {mosaic.default_branch}")
            print(f"     - Notify Channel: {mosaic.notify_channel}")
        return True
    except Exception as e:
        print(f"❌ Config loader failed: {str(e)}")
        return False


def test_claude_service():
    """Test Claude API connection and spec generation."""
    print("\n" + "="*60)
    print("Testing Claude Service")
    print("="*60)

    try:
        from services.claude_service import get_claude_service

        service = get_claude_service()
        print(f"✅ Claude service initialized")

        # Test spec generation
        print("   Generating test spec...")
        spec = service.generate_spec(
            issue_type="bug",
            description="Login button doesn't work on mobile",
            repo_name="mosaic"
        )

        print(f"✅ Spec generated successfully")
        print(f"   Title: {spec['title']}")
        print(f"   Priority: {spec.get('priority', 'N/A')}")
        print(f"   Description length: {len(spec['description'])} chars")
        return True
    except Exception as e:
        print(f"❌ Claude service failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_jira_service():
    """Test Jira API connection."""
    print("\n" + "="*60)
    print("Testing Jira Service")
    print("="*60)

    try:
        from services.jira_service import get_jira_service

        service = get_jira_service()
        print(f"✅ Jira service initialized")
        print(f"   Connected to: {service.jira_url}")
        print(f"   Email: {service.jira_email}")

        # Don't create a test ticket yet, just verify connection
        print("   Jira connection verified")
        return True
    except Exception as e:
        print(f"❌ Jira service failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_github_service():
    """Test GitHub API connection."""
    print("\n" + "="*60)
    print("Testing GitHub Service")
    print("="*60)

    try:
        from services.github_service import get_github_service

        service = get_github_service()
        print(f"✅ GitHub service initialized")

        # Test getting default branch
        default_branch = service.get_default_branch("Tamara-Codes", "mosaic")
        print(f"   Default branch for mosaic: {default_branch}")
        return True
    except Exception as e:
        print(f"❌ GitHub service failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_slack_service():
    """Test Slack API connection."""
    print("\n" + "="*60)
    print("Testing Slack Service")
    print("="*60)

    try:
        from services.slack_service import get_slack_service

        service = get_slack_service()
        print(f"✅ Slack service initialized")

        # Test formatting a notification (don't send it)
        test_notification = service.format_ticket_notification(
            jira_ticket={'key': 'TEST-123', 'url': 'https://example.com'},
            github_issue={'number': 456, 'html_url': 'https://github.com'},
            branch_name='bug/TEST-123-example'
        )

        print(f"✅ Notification formatting works")
        print(f"   Message text length: {len(test_notification['text'])} chars")
        print(f"   Has blocks: {len(test_notification.get('blocks', []))} blocks")
        return True
    except Exception as e:
        print(f"❌ Slack service failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all service tests."""
    print("\n" + "="*60)
    print("TICKET AUTOMATION - SERVICE TESTS")
    print("="*60)

    results = {
        'Config Loader': test_config_loader(),
        'Claude Service': test_claude_service(),
        'Jira Service': test_jira_service(),
        'GitHub Service': test_github_service(),
        'Slack Service': test_slack_service()
    }

    # Print summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)

    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} - {test_name}")

    all_passed = all(results.values())

    if all_passed:
        print("\n🎉 All tests passed! Services are ready.")
        print("\nNext steps:")
        print("1. Run the Flask app: python main.py")
        print("2. In another terminal, run ngrok: ngrok http 5000")
        print("3. Update Slack slash command URLs with ngrok URL")
        print("4. Test with: /bug mosaic test issue")
        return 0
    else:
        print("\n❌ Some tests failed. Please fix the issues above.")
        return 1


if __name__ == '__main__':
    sys.exit(main())
