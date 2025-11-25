"""LLM-powered restaurant search and recommendation tool."""

from __future__ import annotations

from typing import Any

from config import config
from llm.gemini_client import GeminiClient
from llm.prompts import RESTAURANT_SEARCH
from .base import BaseTool, ToolResult


class RestaurantSearchTool(BaseTool):
    """
    Finds and recommends restaurants using LLM knowledge.

    This tool leverages Gemini's knowledge to provide personalized
    restaurant recommendations based on user preferences and history.
    """

    def __init__(self, llm_client: GeminiClient) -> None:
        """
        Initialize the restaurant search tool.

        Args:
            llm_client: Gemini client for LLM calls.
        """
        self._llm = llm_client

    @property
    def name(self) -> str:
        return "restaurant_search"

    @property
    def description(self) -> str:
        return "Searches for and recommends restaurants based on user preferences"

    def execute(self, user_input: str, **kwargs: Any) -> ToolResult:
        """
        Search for restaurants matching user request.

        Args:
            user_input: User's search request.
            preferences: User preferences summary.
            history: Restaurant history summary.

        Returns:
            ToolResult with restaurant recommendations.
        """
        preferences = kwargs.get("preferences", "No preferences recorded")
        history = kwargs.get("history", "No previous recommendations")

        try:
            prompt = RESTAURANT_SEARCH.format(
                user_input=user_input,
                preferences=preferences,
                history=history,
            )

            response = self._llm.generate(
                prompt=prompt,
                temperature=0.8,  # Higher creativity for varied recommendations
                max_output_tokens=1500,  # Allow for detailed recommendations
            )

            if config.DEBUG:
                print(f"[DEBUG] Restaurant search completed")

            return ToolResult.ok(
                data={"recommendations": response},
                message=response,
            )

        except Exception as e:
            if config.DEBUG:
                print(f"[DEBUG] Restaurant search error: {e}")
            return ToolResult.fail(
                error=str(e),
                message="I'm having trouble finding restaurants right now. Please try again in a moment.",
            )
