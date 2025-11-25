"""LLM-powered action planner for multi-step task execution."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional

from config import config
from llm.gemini_client import GeminiClient
from llm.prompts import ACTION_PLANNER


class ActionType(Enum):
    """Types of actions the agent can take."""

    PREFERENCE_UPDATE = "preference_update"
    RESTAURANT_SEARCH = "restaurant_search"
    GENERAL_CHAT = "general_chat"
    FEEDBACK = "feedback"
    HISTORY_QUERY = "history_query"
    WEB_SEARCH = "web_search"
    HELP = "help"
    QUIT = "quit"


@dataclass
class Action:
    """Represents a single action to be executed."""

    action_type: ActionType
    context: str  # The relevant portion of input for this action
    priority: int = 1  # Lower = higher priority (1 is highest)
    reasoning: str = ""  # Why this action was chosen

    @classmethod
    def from_dict(cls, data: dict) -> Action:
        """Create an Action from a dictionary."""
        action_type_str = data.get("action_type", "general_chat").lower()
        try:
            action_type = ActionType(action_type_str)
        except ValueError:
            action_type = ActionType.GENERAL_CHAT

        return cls(
            action_type=action_type,
            context=data.get("context", ""),
            priority=data.get("priority", 1),
            reasoning=data.get("reasoning", ""),
        )


@dataclass
class ActionPlan:
    """A plan containing multiple actions to execute."""

    actions: List[Action] = field(default_factory=list)
    requires_aggregation: bool = False  # Whether results should be combined
    original_input: str = ""

    def is_single_action(self) -> bool:
        """Check if this plan has only one action."""
        return len(self.actions) == 1

    def get_primary_action(self) -> Optional[Action]:
        """Get the highest priority action."""
        if not self.actions:
            return None
        return min(self.actions, key=lambda a: a.priority)


class ActionPlanner:
    """
    Plans actions by analyzing user input with LLM.

    This enables the agent to handle complex, multi-faceted inputs
    by decomposing them into multiple executable actions.
    """

    def __init__(self, llm_client: GeminiClient) -> None:
        """
        Initialize the action planner.

        Args:
            llm_client: Gemini client for LLM calls.
        """
        self._llm = llm_client

    def plan(self, user_input: str, conversation_context: str = "") -> ActionPlan:
        """
        Analyze user input and create an execution plan.

        Args:
            user_input: The user's message.
            conversation_context: Optional context from conversation history.

        Returns:
            ActionPlan with list of actions to execute.
        """
        user_input = user_input.strip()

        if not user_input:
            return ActionPlan(
                actions=[Action(ActionType.GENERAL_CHAT, "")],
                original_input=user_input,
            )

        # Quick pattern matching for simple cases
        quick_action = self._quick_match(user_input)
        if quick_action:
            return ActionPlan(
                actions=[quick_action],
                original_input=user_input,
            )

        # Use LLM for complex input analysis
        return self._llm_plan(user_input, conversation_context)

    def _quick_match(self, user_input: str) -> Optional[Action]:
        """
        Fast pattern matching for simple, unambiguous inputs.

        Returns None if input is complex and needs LLM analysis.
        """
        lower = user_input.lower().strip()

        # Exact matches for simple commands
        if lower in ("quit", "exit", "bye", "goodbye", "q"):
            return Action(ActionType.QUIT, user_input, priority=1)

        if lower in ("help", "?", "what can you do"):
            return Action(ActionType.HELP, user_input, priority=1)

        # Check for complexity indicators that require LLM planning
        complexity_indicators = [
            # Multiple clauses
            " and ", " also ", " plus ", " as well ",
            # Multiple sentences
            ". ", "! ",
            # Conjunctions suggesting multiple topics
            ", i ", ", my ", ", we ",
        ]

        for indicator in complexity_indicators:
            if indicator in lower:
                return None  # Needs LLM analysis

        return None  # Default to LLM analysis

    def _llm_plan(self, user_input: str, conversation_context: str) -> ActionPlan:
        """
        Use LLM to analyze input and create action plan.

        Args:
            user_input: The user's message.
            conversation_context: Context from conversation.

        Returns:
            ActionPlan with decomposed actions.
        """
        try:
            prompt = ACTION_PLANNER.format(
                user_input=user_input,
                conversation_context=conversation_context or "No prior context",
            )

            response = self._llm.generate_json(prompt)

            # Parse the JSON response
            json_str = response.strip()
            if json_str.startswith("```"):
                lines = json_str.split("\n")
                json_str = "\n".join(
                    line for line in lines if not line.startswith("```")
                )

            plan_data = json.loads(json_str)

            if config.DEBUG:
                print(f"[DEBUG] Action plan: {json.dumps(plan_data, indent=2)}")

            # Build actions from response
            actions = []
            actions_data = plan_data.get("actions", [])

            if not actions_data:
                # Fallback: if no actions, treat as general chat
                actions = [Action(ActionType.GENERAL_CHAT, user_input)]
            else:
                for action_data in actions_data:
                    action = Action.from_dict(action_data)
                    # Use original input if context is empty
                    if not action.context:
                        action.context = user_input
                    actions.append(action)

            # Sort by priority
            actions.sort(key=lambda a: a.priority)

            return ActionPlan(
                actions=actions,
                requires_aggregation=len(actions) > 1,
                original_input=user_input,
            )

        except json.JSONDecodeError as e:
            if config.DEBUG:
                print(f"[DEBUG] JSON parse error in planner: {e}")
            # Fallback to general chat
            return ActionPlan(
                actions=[Action(ActionType.GENERAL_CHAT, user_input)],
                original_input=user_input,
            )

        except Exception as e:
            if config.DEBUG:
                print(f"[DEBUG] Planner error: {e}")
            # Fallback to general chat
            return ActionPlan(
                actions=[Action(ActionType.GENERAL_CHAT, user_input)],
                original_input=user_input,
            )
