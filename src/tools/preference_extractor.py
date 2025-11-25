"""LLM-powered preference extraction tool."""

from __future__ import annotations

import json
from typing import Any

from config import config
from llm.gemini_client import GeminiClient
from llm.prompts import PREFERENCE_EXTRACTOR
from .base import BaseTool, ToolResult


class PreferenceExtractorTool(BaseTool):
    """
    Extracts user preferences from natural language using LLM.

    This tool analyzes user messages to identify food preferences,
    dietary restrictions, and other dining preferences.
    """

    def __init__(self, llm_client: GeminiClient) -> None:
        """
        Initialize the preference extractor.

        Args:
            llm_client: Gemini client for LLM calls.
        """
        self._llm = llm_client

    @property
    def name(self) -> str:
        return "preference_extractor"

    @property
    def description(self) -> str:
        return "Extracts food and dining preferences from user messages"

    def execute(self, user_input: str, **kwargs: Any) -> ToolResult:
        """
        Extract preferences from user input.

        Args:
            user_input: User's message containing preferences.
            current_preferences: Current preferences summary for context.

        Returns:
            ToolResult with extracted preferences dict.
        """
        current_preferences = kwargs.get("current_preferences", "None recorded")

        try:
            prompt = PREFERENCE_EXTRACTOR.format(
                user_input=user_input,
                current_preferences=current_preferences,
            )

            response = self._llm.generate_json(prompt=prompt)

            # Parse JSON response
            # Handle potential markdown code blocks
            json_str = response.strip()
            if json_str.startswith("```"):
                # Remove markdown code blocks
                lines = json_str.split("\n")
                json_str = "\n".join(
                    line for line in lines
                    if not line.startswith("```")
                )

            preferences = json.loads(json_str)

            if not preferences:
                return ToolResult.ok(
                    data={},
                    message="No new preferences found in the message.",
                )

            if config.DEBUG:
                print(f"[DEBUG] Extracted preferences: {preferences}")

            # Build a human-readable summary
            summary_parts = []
            if preferences.get("cuisines_liked"):
                summary_parts.append(f"you enjoy {', '.join(preferences['cuisines_liked'])}")
            if preferences.get("cuisines_disliked"):
                summary_parts.append(f"you avoid {', '.join(preferences['cuisines_disliked'])}")
            if preferences.get("dietary_restrictions"):
                summary_parts.append(f"you're {', '.join(preferences['dietary_restrictions'])}")
            if preferences.get("price_preference"):
                summary_parts.append(f"you prefer {preferences['price_preference']} dining")
            if preferences.get("spice_tolerance"):
                summary_parts.append(f"you like {preferences['spice_tolerance']} spice levels")
            if preferences.get("location"):
                summary_parts.append(f"you're usually in {preferences['location']}")

            if summary_parts:
                message = "Got it! I'll remember that " + ", ".join(summary_parts) + "."
            else:
                message = "I've noted your preferences."

            return ToolResult.ok(data=preferences, message=message)

        except json.JSONDecodeError as e:
            if config.DEBUG:
                print(f"[DEBUG] JSON parse error: {e}")
            return ToolResult.fail(
                error=str(e),
                message="I had trouble understanding your preferences. Could you rephrase?",
            )
        except Exception as e:
            if config.DEBUG:
                print(f"[DEBUG] Preference extraction error: {e}")
            return ToolResult.fail(
                error=str(e),
                message="Sorry, I couldn't process that. Please try again.",
            )
