"""LLM-powered web search tool using Gemini's Google Search grounding."""

from __future__ import annotations

from typing import Any

from config import config
from llm.gemini_client import GeminiClient
from llm.prompts import WEB_SEARCH
from .base import BaseTool, ToolResult


class WebSearchTool(BaseTool):
    """
    Answers general knowledge questions using Google Search grounding.

    This tool leverages Gemini's ability to search Google and provide
    up-to-date information about current events, news, people, and more.
    """

    def __init__(self, llm_client: GeminiClient) -> None:
        """
        Initialize the web search tool.

        Args:
            llm_client: Gemini client for LLM calls.
        """
        self._llm = llm_client

    @property
    def name(self) -> str:
        return "web_search"

    @property
    def description(self) -> str:
        return "Searches the web to answer general knowledge questions"

    def execute(self, user_input: str, **kwargs: Any) -> ToolResult:
        """
        Search the web and answer the user's question.

        Args:
            user_input: User's question.

        Returns:
            ToolResult with the answer and source information.
        """
        try:
            # Use the web search prompt
            prompt = WEB_SEARCH.format(user_input=user_input)

            # Generate with Google Search grounding
            result = self._llm.generate_with_search(
                prompt=prompt,
                temperature=0.7,
                max_output_tokens=1024,
            )

            if config.DEBUG:
                print(f"[DEBUG] Web search completed")
                print(f"[DEBUG] Search queries: {result.search_queries}")
                print(f"[DEBUG] Sources: {result.sources}")

            # Build response with sources if available
            response_text = result.text

            # Add sources footer if we have them
            if result.sources:
                sources_list = "\n".join(f"  - {src}" for src in result.sources[:3])
                response_text += f"\n\n📚 *Sources:*\n{sources_list}"

            return ToolResult.ok(
                data={
                    "answer": result.text,
                    "search_queries": result.search_queries,
                    "sources": result.sources,
                },
                message=response_text,
            )

        except Exception as e:
            if config.DEBUG:
                print(f"[DEBUG] Web search error: {e}")
                import traceback
                traceback.print_exc()

            return ToolResult.fail(
                error=str(e),
                message="I couldn't search for that information right now. Please try again in a moment.",
            )
