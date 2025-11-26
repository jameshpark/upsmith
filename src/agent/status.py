"""Status reporting system for progress indication.

Provides a callback-based system for reporting progress to the user
during agent processing.
"""

from typing import Callable, Optional
from enum import Enum

from agent.planner import ActionType


# Type alias for status callback function
StatusCallback = Callable[[str], None]


class StatusPhase(Enum):
    """Phases of agent processing."""

    INITIALIZING = "initializing"
    UNDERSTANDING = "understanding"
    PLANNING = "planning"
    EXECUTING = "executing"
    AGGREGATING = "aggregating"
    COMPLETE = "complete"


# Mapping of action types to user-friendly status messages
ACTION_STATUS_MESSAGES: dict[ActionType, str] = {
    ActionType.PREFERENCE_UPDATE: "Noting your preferences...",
    ActionType.RESTAURANT_SEARCH: "Searching for restaurants...",
    ActionType.GENERAL_CHAT: "Thinking...",
    ActionType.FEEDBACK: "Recording your feedback...",
    ActionType.HISTORY_QUERY: "Checking your history...",
    ActionType.WEB_SEARCH: "Searching the web...",
    ActionType.HELP: "Getting help info...",
    ActionType.QUIT: "Saving your data...",
}


def get_action_status_message(action_type: ActionType) -> str:
    """
    Get user-friendly status message for an action type.

    Args:
        action_type: The type of action being executed.

    Returns:
        Human-readable status message.
    """
    return ACTION_STATUS_MESSAGES.get(action_type, "Processing...")


def create_noop_callback() -> StatusCallback:
    """Create a no-op status callback for when status reporting isn't needed."""
    return lambda _: None
