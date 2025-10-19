"""
Main Flask application for ticket automation service.
Handles webhooks from Slack and Loom, orchestrates ticket creation.
"""

import os
import logging
from flask import Flask, request, jsonify
from dotenv import load_dotenv

from handlers.slack_handler import handle_slack_command
from handlers.loom_handler import handle_loom_webhook

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=os.getenv('LOG_LEVEL', 'INFO'),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint for monitoring."""
    return jsonify({
        'status': 'healthy',
        'service': 'ticket-automation'
    }), 200


@app.route('/webhooks/slack', methods=['POST'])
def slack_webhook():
    """
    Handles Slack slash commands.
    Expected commands: /bug, /feature, /blocker
    Format: /{command} <repo-name> <description>
    """
    try:
        # Verify Slack request signature (security)
        # TODO: Implement signature verification

        data = request.form
        logger.info(f"Received Slack command: {data.get('command')} from user {data.get('user_name')}")

        # Handle the command asynchronously
        result = handle_slack_command(data)

        return jsonify(result), 200

    except Exception as e:
        logger.error(f"Error handling Slack webhook: {str(e)}", exc_info=True)
        return jsonify({
            'text': f'❌ Error: {str(e)}',
            'response_type': 'ephemeral'
        }), 500


@app.route('/webhooks/loom', methods=['POST'])
def loom_webhook():
    """
    Handles Loom transcription webhooks.
    Receives standup transcription and creates multiple tickets.
    """
    try:
        data = request.json
        logger.info(f"Received Loom webhook for video: {data.get('video_id')}")

        # Handle the transcription
        result = handle_loom_webhook(data)

        return jsonify(result), 200

    except Exception as e:
        logger.error(f"Error handling Loom webhook: {str(e)}", exc_info=True)
        return jsonify({
            'error': str(e)
        }), 500


if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('ENVIRONMENT', 'production') == 'development'

    logger.info(f"Starting ticket automation service on port {port}")
    app.run(host='0.0.0.0', port=port, debug=debug)
