"""Core Restaurant Agent with orchestration logic."""

from __future__ import annotations

import json
from typing import Optional, Tuple

from config import config
from llm.gemini_client import GeminiClient
from llm.prompts import (
    GENERAL_CHAT,
    FEEDBACK_PROCESSOR,
    HELP_MESSAGE,
    WELCOME_NEW_USER,
    WELCOME_RETURNING_USER,
)
from .memory import MemoryManager
from .router import Intent, IntentRouter
from tools.preference_extractor import PreferenceExtractorTool
from tools.restaurant_search import RestaurantSearchTool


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
        # Initialize LLM client (singleton)
        self._llm = GeminiClient()

        # Initialize memory manager
        from pathlib import Path
        memory_path = Path(memory_file) if memory_file else None
        self._memory = MemoryManager(memory_path)

        # Initialize router and tools
        self._router = IntentRouter(self._llm)
        self._preference_tool = PreferenceExtractorTool(self._llm)
        self._search_tool = RestaurantSearchTool(self._llm)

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

    def process(self, user_input: str) -> Tuple[str, Intent]:
        """
        Process user input and generate a response.

        Args:
            user_input: The user's message.

        Returns:
            Tuple of (response_text, detected_intent).
        """
        user_input = user_input.strip()

        if not user_input:
            return "I didn't catch that. What can I help you with?", Intent.GENERAL_CHAT

        # Classify intent
        intent, confidence = self._router.classify(user_input)

        if config.DEBUG:
            print(f"[DEBUG] Intent: {intent.value}, Confidence: {confidence:.2f}")

        # Route to appropriate handler
        handlers = {
            Intent.GENERAL_CHAT: self._handle_general_chat,
            Intent.RESTAURANT_SEARCH: self._handle_restaurant_search,
            Intent.PREFERENCE_UPDATE: self._handle_preference_update,
            Intent.FEEDBACK: self._handle_feedback,
            Intent.HELP: self._handle_help,
            Intent.QUIT: self._handle_quit,
        }

        handler = handlers.get(intent, self._handle_general_chat)
        response = handler(user_input)

        return response, intent

    def _handle_general_chat(self, user_input: str) -> str:
        """Handle general conversation."""
        try:
            # Build context for general chat
            preferences = self._memory.get_preferences_summary()
            user_name = self._memory.memory.user_name

            user_name_context = f"User's name: {user_name}" if user_name else "User hasn't shared their name"

            prompt = GENERAL_CHAT.format(
                user_input=user_input,
                preferences=preferences,
                session_count=self._memory.session_count,
                user_name_context=user_name_context,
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
            # Try to extract restaurant names from the recommendation
            # to add to history (simplified approach)
            self._try_record_recommendations(result.message)
            return result.message
        else:
            return result.message

    def _try_record_recommendations(self, recommendations: str) -> None:
        """Try to extract and record restaurant names from recommendations."""
        # This is a simplified approach - in production, you'd use structured output
        # For now, we'll just note that recommendations were made
        if config.DEBUG:
            print("[DEBUG] Recommendations made (not parsing individual restaurants)")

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
                # Try to update existing record
                updated = self._memory.update_restaurant_feedback(
                    restaurant_name=restaurant_name,
                    feedback=sentiment,
                    notes=notes,
                )

                if updated:
                    if sentiment == "positive":
                        return f"Wonderful! I'm glad you enjoyed {restaurant_name}! I'll keep that in mind for future recommendations."
                    elif sentiment == "negative":
                        return f"I'm sorry {restaurant_name} didn't meet your expectations. I'll take that into account and find you something better next time!"
                    else:
                        return f"Thanks for letting me know about your experience at {restaurant_name}!"

            # General feedback response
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

    def _handle_help(self, user_input: str) -> str:
        """Handle help requests."""
        return HELP_MESSAGE

    def _handle_quit(self, user_input: str) -> str:
        """Handle quit requests."""
        self._memory.save()  # Ensure memory is saved
        return "Thanks for chatting! Your preferences have been saved. See you next time!"
