"""
Loom Handler (DEFERRED)
Placeholder for future Loom transcription webhook handling.
"""

import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


def handle_loom_webhook(loom_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle Loom transcription webhook.

    NOTE: This is a placeholder. Loom integration is deferred for later implementation.

    Args:
        loom_data: Loom webhook payload

    Returns:
        Response dictionary
    """
    logger.info("Received Loom webhook (not implemented yet)")
    logger.debug(f"Loom data: {loom_data}")

    return {
        'status': 'not_implemented',
        'message': 'Loom integration is not yet implemented'
    }
