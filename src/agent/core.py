"""Core Restaurant Agent with orchestration logic."""

from __future__ import annotations

import json
from typing import List, Optional, Tuple

from config import config
from llm.gemini_client import GeminiClient
from llm.prompts import (
    GENERAL_CHAT,
    FEEDBACK_PROCESSOR,
    HELP_MESSAGE,
    WELCOME_NEW_USER,
    WELCOME_RETURNING_USER,
    HISTORY_RESPONSE,
)
from .memory import MemoryManager
from .router import Intent, IntentRouter
from .planner import ActionPlanner, ActionPlan, Action, ActionType
from .status import StatusCallback, get_action_status_message, create_noop_callback
from tools.preference_extractor import PreferenceExtractorTool
from tools.restaurant_search import RestaurantSearchTool
from tools.web_search import WebSearchTool


class RestaurantAgent:
    """
    Main restaurant recommendation agent.

    Coordinates between intent routing, memory, and specialized tools
    to provide personalized restaurant recommendations.
    """

    def __init__(self, memory_file: Optional[str] = None) -> None:
        """
        Initialize the restaurant agent.

        Args:
            memory_file: Optional path to memory file.
        """
        # NOTE: I'd normally use a client interface/ABC in place of a concrete GeminiClient here for flexibility..
        self._llm = GeminiClient()

        # Initialize memory manager
        from pathlib import Path
        memory_path = Path(memory_file) if memory_file else None
        self._memory = MemoryManager(memory_path)

        # Initialize router, planner, and tools
        self._router = IntentRouter(self._llm)
        self._planner = ActionPlanner(self._llm)
        self._preference_tool = PreferenceExtractorTool(self._llm)
        self._search_tool = RestaurantSearchTool(self._llm)
        self._web_search_tool = WebSearchTool(self._llm)

        # At session start, summarize old conversation turns if needed
        self._memory.summarize_old_turns(self._llm)

        if config.DEBUG:
            print("[DEBUG] RestaurantAgent initialized")

    @property
    def memory(self) -> MemoryManager:
        """Access the memory manager."""
        return self._memory

    def get_welcome_message(self) -> str:
        """
        Get an appropriate welcome message based on user history.

        Returns:
            Welcome message string.
        """
        if self._memory.is_returning_user():
            pref_summary = self._memory.get_preferences_summary()
            return WELCOME_RETURNING_USER.format(preference_summary=pref_summary)
        else:
            return WELCOME_NEW_USER

    def process(
        self,
        user_input: str,
        status_callback: StatusCallback | None = None,
    ) -> Tuple[str, Intent]:
        """
        Process user input and generate a response.

        Uses intelligent action planning to handle complex, multi-faceted inputs
        that may require multiple tool executions.

        Args:
            user_input: The user's message.
            status_callback: Optional callback to report progress to the user.

        Returns:
            Tuple of (response_text, detected_intent).
        """
        # Use noop callback if none provided
        report_status = status_callback or create_noop_callback()

        user_input = user_input.strip()

        if not user_input:
            return "I didn't catch that. What can I help you with?", Intent.GENERAL_CHAT

        # Use the action planner to analyze input and create execution plan
        try:
            # Gather context
            report_status("Loading your preferences...")
            conversation_context = self._build_conversation_context()

            # Plan
            report_status("Understanding your request...")
            plan = self._planner.plan(user_input, conversation_context)

            if config.DEBUG:
                print(f"[DEBUG] Action plan: {len(plan.actions)} actions")
                for action in plan.actions:
                    print(f"[DEBUG]   - {action.action_type.value}: {action.context[:50]}...")

            # Execute
            results = self._execute_plan(plan, report_status)

            # Determine primary intent for return value (for quit handling, etc.)
            primary_intent = self._action_type_to_intent(
                plan.get_primary_action().action_type if plan.get_primary_action() else ActionType.GENERAL_CHAT
            )

            # Aggregate results into response
            if len(results) == 1:
                response = results[0]
            else:
                report_status("Preparing response...")
                response = self._aggregate_responses(results, plan)

            # Record conversation turn (don't record quit)
            if primary_intent != Intent.QUIT:
                self._memory.add_turn(
                    user_message=user_input,
                    agent_response=response,
                    intent=primary_intent.value,
                )

            return response, primary_intent

        except Exception as e:
            if config.DEBUG:
                print(f"[DEBUG] Process error: {e}")
                import traceback
                traceback.print_exc()

            # Fallback to simple routing on error
            return self._fallback_process(user_input, report_status)

    def _fallback_process(
        self,
        user_input: str,
        report_status: StatusCallback,
    ) -> Tuple[str, Intent]:
        """
        Fallback to simple intent routing if planning fails.

        Args:
            user_input: The user's message.
            report_status: Callback to report progress to the user.

        Returns:
            Tuple of (response_text, detected_intent).
        """
        report_status("Analyzing your request...")
        intent, confidence = self._router.classify(user_input)

        if config.DEBUG:
            print(f"[DEBUG] Fallback routing - Intent: {intent.value}, Confidence: {confidence:.2f}")

        # Map intents to status messages for the fallback path
        intent_status_map = {
            Intent.GENERAL_CHAT: "Thinking...",
            Intent.RESTAURANT_SEARCH: "Searching for restaurants...",
            Intent.PREFERENCE_UPDATE: "Noting your preferences...",
            Intent.FEEDBACK: "Recording your feedback...",
            Intent.HISTORY_QUERY: "Checking your history...",
            Intent.WEB_SEARCH: "Searching the web...",
            Intent.HELP: "Getting help info...",
            Intent.QUIT: "Saving your data...",
        }
        report_status(intent_status_map.get(intent, "Processing..."))

        handlers = {
            Intent.GENERAL_CHAT: self._handle_general_chat,
            Intent.RESTAURANT_SEARCH: self._handle_restaurant_search,
            Intent.PREFERENCE_UPDATE: self._handle_preference_update,
            Intent.FEEDBACK: self._handle_feedback,
            Intent.HISTORY_QUERY: self._handle_history_query,
            Intent.WEB_SEARCH: self._handle_web_search,
            Intent.HELP: self._handle_help,
            Intent.QUIT: self._handle_quit,
        }

        handler = handlers.get(intent, self._handle_general_chat)
        response = handler(user_input)

        # Record conversation turn for fallback path too
        if intent != Intent.QUIT:
            self._memory.add_turn(
                user_message=user_input,
                agent_response=response,
                intent=intent.value,
            )

        return response, intent

    def _build_conversation_context(self) -> str:
        """
        Build comprehensive conversation context for the action planner.

        Combines user preferences with conversation history for richer context.

        Returns:
            Formatted context string.
        """
        parts = []

        pref_summary = self._memory.get_preferences_summary()
        if pref_summary and pref_summary != "No preferences recorded yet.":
            parts.append(f"User Preferences: {pref_summary}")

        conv_summary = self._memory.get_conversation_summary_for_prompt()
        if conv_summary and conv_summary != "This is the start of the conversation.":
            parts.append(f"Conversation: {conv_summary}")

        return " | ".join(parts) if parts else "New conversation, no prior context."

    def _execute_plan(
        self,
        plan: ActionPlan,
        report_status: StatusCallback,
    ) -> List[str]:
        """
        Execute all actions in the plan and collect results.

        Args:
            plan: The action plan to execute.
            report_status: Callback to report progress to the user.

        Returns:
            List of response strings from each action.
        """
        results = []

        for action in plan.actions:
            try:
                # Report status for this action type
                status_msg = get_action_status_message(action.action_type)
                report_status(status_msg)

                result = self._execute_action(action)
                if result:  # Only add non-empty results
                    results.append(result)
            except Exception as e:
                if config.DEBUG:
                    print(f"[DEBUG] Action execution error ({action.action_type.value}): {e}")
                # Continue with other actions even if one fails

        return results if results else ["I'm here to help! What would you like to know about restaurants?"]

    def _execute_action(self, action: Action) -> str:
        """
        Execute a single action.

        Args:
            action: The action to execute.

        Returns:
            Response string from the action.
        """
        action_handlers = {
            ActionType.GENERAL_CHAT: self._handle_general_chat,
            ActionType.RESTAURANT_SEARCH: self._handle_restaurant_search,
            ActionType.PREFERENCE_UPDATE: self._handle_preference_update,
            ActionType.FEEDBACK: self._handle_feedback,
            ActionType.HISTORY_QUERY: self._handle_history_query,
            ActionType.WEB_SEARCH: self._handle_web_search,
            ActionType.HELP: self._handle_help,
            ActionType.QUIT: self._handle_quit,
        }

        handler = action_handlers.get(action.action_type, self._handle_general_chat)
        return handler(action.context)

    def _aggregate_responses(self, results: List[str], plan: ActionPlan) -> str:
        """
        Combine multiple action results into a coherent response.

        Args:
            results: List of response strings.
            plan: The original action plan for context.

        Returns:
            Aggregated response string.
        """
        if not results:
            return "I'm here to help! What would you like to know about restaurants?"

        if len(results) == 1:
            return results[0]

        # For multiple results, combine them naturally
        # Remove any duplicate or overlapping content
        unique_results = []
        for result in results:
            # A naive noise reduction strat: very short result are likely "OK", "Done", "Got it" like strings, don't need
            if len(result) > 10 and result not in unique_results:
                unique_results.append(result)

        if not unique_results:
            return results[0] if results else "I'm here to help!"

        if len(unique_results) == 1:
            return unique_results[0]

        combined = unique_results[0]
        for result in unique_results[1:]:
            combined += "\n\n" + result

        return combined

    def _action_type_to_intent(self, action_type: ActionType) -> Intent:
        """
        Convert ActionType to Intent for compatibility.

        Args:
            action_type: The action type.

        Returns:
            Corresponding Intent enum value.
        """
        mapping = {
            ActionType.GENERAL_CHAT: Intent.GENERAL_CHAT,
            ActionType.RESTAURANT_SEARCH: Intent.RESTAURANT_SEARCH,
            ActionType.PREFERENCE_UPDATE: Intent.PREFERENCE_UPDATE,
            ActionType.FEEDBACK: Intent.FEEDBACK,
            ActionType.HISTORY_QUERY: Intent.HISTORY_QUERY,
            ActionType.WEB_SEARCH: Intent.WEB_SEARCH,
            ActionType.HELP: Intent.HELP,
            ActionType.QUIT: Intent.QUIT,
        }
        return mapping.get(action_type, Intent.GENERAL_CHAT)

    def _handle_general_chat(self, user_input: str) -> str:
        """Handle general conversation."""
        try:
            # Build context for general chat
            preferences = self._memory.get_preferences_summary()
            user_name = self._memory.memory.user_name
            conversation_history = self._memory.get_conversation_context()

            user_name_context = f"User's name: {user_name}" if user_name else "User hasn't shared their name"

            prompt = GENERAL_CHAT.format(
                user_input=user_input,
                preferences=preferences,
                session_count=self._memory.session_count,
                user_name_context=user_name_context,
                conversation_history=conversation_history,
            )

            response = self._llm.generate(
                prompt=prompt,
                temperature=0.7,
                max_output_tokens=500,
            )

            return response

        except Exception as e:
            if config.DEBUG:
                print(f"[DEBUG] General chat error: {e}")
            return "I'm here to help you find great restaurants! What are you in the mood for?"

    def _handle_web_search(self, user_input: str) -> str:
        """Handle general knowledge questions using web search."""
        try:
            result = self._web_search_tool.execute(user_input=user_input)

            if result.success:
                return result.message
            else:
                return result.message

        except Exception as e:
            if config.DEBUG:
                print(f"[DEBUG] Web search error: {e}")
                import traceback
                traceback.print_exc()
            return "I couldn't search for that information right now. Is there anything else I can help you with?"

    def _handle_restaurant_search(self, user_input: str) -> str:
        """Handle restaurant search requests."""
        preferences = self._memory.get_preferences_summary()
        history = self._memory.get_history_summary()

        result = self._search_tool.execute(
            user_input=user_input,
            preferences=preferences,
            history=history,
        )

        if result.success:
            # Extract and save recommended restaurants to memory
            restaurants = result.data.get("restaurants", [])
            self._record_recommendations(restaurants)
            return result.message
        else:
            return result.message

    def _record_recommendations(self, restaurants: list[dict]) -> None:
        """Record recommended restaurants to memory."""
        for restaurant in restaurants:
            name = restaurant.get("name", "").strip()
            cuisine = restaurant.get("cuisine", "Unknown").strip()

            if name:
                # Check if already recommended (avoid duplicates)
                existing = self._memory.find_restaurant_by_name(name)
                if not existing:
                    self._memory.add_restaurant(name=name, cuisine=cuisine)
                    if config.DEBUG:
                        print(f"[DEBUG] Recorded recommendation: {name} ({cuisine})")

    def _handle_preference_update(self, user_input: str) -> str:
        """Handle preference updates from user."""
        current_prefs = self._memory.get_preferences_summary()

        result = self._preference_tool.execute(
            user_input=user_input,
            current_preferences=current_prefs,
        )

        if result.success and result.data:
            # Update memory with new preferences
            self._memory.update_preferences(result.data)
            return result.message
        elif result.success:
            # No new preferences found, acknowledge anyway
            return "Thanks for sharing! Is there anything specific about your food preferences you'd like me to know?"
        else:
            return result.message

    def _handle_feedback(self, user_input: str) -> str:
        """Handle feedback about restaurants."""
        try:
            history = self._memory.get_history_summary()

            prompt = FEEDBACK_PROCESSOR.format(
                user_input=user_input,
                history=history,
            )

            response = self._llm.generate_json(prompt)

            # Parse feedback JSON
            json_str = response.strip()
            if json_str.startswith("```"):
                lines = json_str.split("\n")
                json_str = "\n".join(
                    line for line in lines
                    if not line.startswith("```")
                )

            feedback = json.loads(json_str)

            restaurant_name = feedback.get("restaurant_name")
            sentiment = feedback.get("sentiment", "neutral")
            notes = feedback.get("notes", "")

            if restaurant_name:
                # Try to update existing record first
                updated = self._memory.update_restaurant_feedback(
                    restaurant_name=restaurant_name,
                    feedback=sentiment,
                    notes=notes,
                )

                if not updated:
                    # Restaurant not in history - add it as visited
                    # This handles cases where user visited a restaurant we didn't recommend
                    cuisine = feedback.get("cuisine", "Unknown")
                    self._memory.add_restaurant(
                        name=restaurant_name,
                        cuisine=cuisine,
                        feedback=sentiment,
                        notes=notes,
                    )
                    if config.DEBUG:
                        print(f"[DEBUG] Added new visited restaurant: {restaurant_name}")

                # Generate response based on sentiment
                if sentiment == "positive":
                    return f"Wonderful! I'm glad you enjoyed {restaurant_name}! I'll keep that in mind for future recommendations."
                elif sentiment == "negative":
                    return f"I'm sorry {restaurant_name} didn't meet your expectations. I'll take that into account and find you something better next time!"
                else:
                    return f"Thanks for letting me know about your experience at {restaurant_name}!"

            # General feedback response (no specific restaurant identified)
            if sentiment == "positive":
                return "That's great to hear! I love knowing when recommendations hit the mark."
            elif sentiment == "negative":
                return "I appreciate you letting me know. I'll use this feedback to give you better recommendations!"
            else:
                return "Thanks for the feedback! It helps me understand your preferences better."

        except Exception as e:
            if config.DEBUG:
                print(f"[DEBUG] Feedback processing error: {e}")
            return "Thanks for the feedback! I'll keep that in mind for future recommendations."

    def _handle_history_query(self, user_input: str) -> str:
        """Handle queries about history (conversations, restaurants visited/recommended)."""
        try:
            recommended_summary = self._memory.get_recommended_restaurants_summary()
            visited_summary = self._memory.get_visited_restaurants_summary()
            conversation_history = self._memory.get_conversation_context()

            prompt = HISTORY_RESPONSE.format(
                user_input=user_input,
                conversation_history=conversation_history,
                recommended_restaurants=recommended_summary,
                visited_restaurants=visited_summary,
            )

            response = self._llm.generate(
                prompt=prompt,
                temperature=0.7,
                max_output_tokens=500,
            )

            return response

        except Exception as e:
            if config.DEBUG:
                print(f"[DEBUG] History query error: {e}")
            # Fallback to direct summary
            visited = self._memory.get_visited_restaurants()
            if visited:
                names = [r.name for r in visited]
                return f"Based on my records, you've been to: {', '.join(names)}"
            else:
                return "I don't have any record of restaurants you've visited yet. Would you like me to recommend some places?"

    @staticmethod
    def _handle_help() -> str:
        """Handle help requests."""
        return HELP_MESSAGE

    def _handle_quit(self) -> str:
        """Handle quit requests."""
        self._memory.save()  # Ensure memory is saved
        return "Thanks for chatting! Your preferences have been saved. See you next time!"
