"""Gemini API client wrapper with retry logic and rate limit handling."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import List, Optional

from google import genai
from google.genai import errors, types

from config import config


@dataclass
class SearchResult:
    """Result from a grounded search query."""

    text: str
    search_queries: List[str]
    sources: List[str]


class GeminiClient:
    """Singleton wrapper for Gemini API with retry logic and error handling."""

    _instance: Optional[GeminiClient] = None
    _client: Optional[genai.Client] = None

    def __new__(cls) -> GeminiClient:
        """Ensure only one instance exists (singleton pattern)."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        """Initialize the Gemini client."""
        if self._initialized:
            return

        self._client = genai.Client(api_key=config.get_api_key())
        self._model = config.PRIMARY_MODEL
        self._fallback_model = config.FALLBACK_MODEL
        self._initialized = True

        if config.DEBUG:
            print(f"[DEBUG] GeminiClient initialized with model: {self._model}")

    def generate(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        temperature: float = 0.7,
        max_output_tokens: int = 1024,
    ) -> str:
        """
        Generate content using Gemini with retry logic.

        Args:
            prompt: The user prompt to send.
            system_instruction: Optional system instruction for context.
            temperature: Creativity level (0.0 to 1.0).
            max_output_tokens: Maximum tokens in response.

        Returns:
            Generated text response.

        Raises:
            RuntimeError: If generation fails after all retries.
        """
        last_error: Optional[Exception] = None
        models_to_try = [self._model, self._fallback_model]

        for model in models_to_try:
            for attempt in range(config.MAX_RETRIES):
                try:
                    if config.DEBUG:
                        print(f"[DEBUG] Attempting generation with {model} (attempt {attempt + 1})")

                    # Build the contents
                    contents = prompt
                    if system_instruction:
                        contents = f"{system_instruction}\n\n{prompt}"

                    response = self._client.models.generate_content(
                        model=model,
                        contents=contents,
                        config={
                            "temperature": temperature,
                            "max_output_tokens": max_output_tokens,
                        },
                    )

                    if response.text:
                        return response.text.strip()
                    else:
                        raise RuntimeError("Empty response from model")

                except errors.APIError as e:
                    last_error = e
                    if config.DEBUG:
                        print(f"[DEBUG] API Error: {e.code} - {e.message}")

                    if e.code == 429:  # Rate limit
                        wait_time = config.RETRY_DELAY * (2 ** attempt)
                        if config.DEBUG:
                            print(f"[DEBUG] Rate limited, waiting {wait_time}s")
                        time.sleep(wait_time)
                    elif e.code == 404:  # Model not found
                        if config.DEBUG:
                            print(f"[DEBUG] Model {model} not found, trying fallback")
                        break  # Try next model
                    else:
                        time.sleep(config.RETRY_DELAY)

                except Exception as e:
                    last_error = e
                    if config.DEBUG:
                        print(f"[DEBUG] Unexpected error: {type(e).__name__}: {e}")
                    time.sleep(config.RETRY_DELAY)

        raise RuntimeError(
            f"Failed to generate content after {config.MAX_RETRIES} retries: {last_error}"
        )

    def generate_json(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        temperature: float = 0.3,
        max_output_tokens: int = 2048,
    ) -> str:
        """
        Generate JSON-formatted content with lower temperature for consistency.

        Args:
            prompt: The prompt requesting JSON output.
            system_instruction: Optional system instruction.
            temperature: Lower temperature for more deterministic output.
            max_output_tokens: Maximum tokens in response (default higher for JSON).

        Returns:
            JSON string response.
        """
        json_prompt = f"{prompt}\n\nRespond ONLY with valid JSON, no markdown or extra text."
        return self.generate(
            prompt=json_prompt,
            system_instruction=system_instruction,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )

    def generate_with_search(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        temperature: float = 0.7,
        max_output_tokens: int = 1024,
    ) -> SearchResult:
        """
        Generate content using Gemini with Google Search grounding.

        This enables the model to search the web for up-to-date information
        to answer questions about current events, news, celebrities, etc.

        Args:
            prompt: The user prompt to send.
            system_instruction: Optional system instruction for context.
            temperature: Creativity level (0.0 to 1.0).
            max_output_tokens: Maximum tokens in response.

        Returns:
            SearchResult with text, search queries, and source URLs.

        Raises:
            RuntimeError: If generation fails after all retries.
        """
        last_error: Optional[Exception] = None
        models_to_try = [self._model, self._fallback_model]

        for model in models_to_try:
            for attempt in range(config.MAX_RETRIES):
                try:
                    if config.DEBUG:
                        print(f"[DEBUG] Search grounding with {model} (attempt {attempt + 1})")

                    # Build the contents
                    contents = prompt
                    if system_instruction:
                        contents = f"{system_instruction}\n\n{prompt}"

                    # Configure Google Search grounding
                    search_config = types.GenerateContentConfig(
                        temperature=temperature,
                        max_output_tokens=max_output_tokens,
                        tools=[
                            types.Tool(google_search=types.GoogleSearch())
                        ],
                    )

                    response = self._client.models.generate_content(
                        model=model,
                        contents=contents,
                        config=search_config,
                    )

                    if response.text:
                        # Extract grounding metadata
                        search_queries = []
                        sources = []

                        if response.candidates and response.candidates[0].grounding_metadata:
                            metadata = response.candidates[0].grounding_metadata

                            # Extract search queries used
                            if hasattr(metadata, "web_search_queries") and metadata.web_search_queries:
                                search_queries = list(metadata.web_search_queries)

                            # Extract source URLs/titles from grounding chunks
                            if hasattr(metadata, "grounding_chunks") and metadata.grounding_chunks:
                                for chunk in metadata.grounding_chunks:
                                    if hasattr(chunk, "web") and chunk.web:
                                        title = getattr(chunk.web, "title", "")
                                        uri = getattr(chunk.web, "uri", "")
                                        if title or uri:
                                            sources.append(title or uri)

                        if config.DEBUG:
                            print(f"[DEBUG] Search queries: {search_queries}")
                            print(f"[DEBUG] Sources: {sources}")

                        return SearchResult(
                            text=response.text.strip(),
                            search_queries=search_queries,
                            sources=sources[:5],  # Limit to 5 sources
                        )
                    else:
                        raise RuntimeError("Empty response from model")

                except errors.APIError as e:
                    last_error = e
                    if config.DEBUG:
                        print(f"[DEBUG] API Error: {e.code} - {e.message}")

                    if e.code == 429:  # Rate limit
                        wait_time = config.RETRY_DELAY * (2 ** attempt)
                        if config.DEBUG:
                            print(f"[DEBUG] Rate limited, waiting {wait_time}s")
                        time.sleep(wait_time)
                    elif e.code == 404:  # Model not found
                        if config.DEBUG:
                            print(f"[DEBUG] Model {model} not found, trying fallback")
                        break  # Try next model
                    else:
                        time.sleep(config.RETRY_DELAY)

                except Exception as e:
                    last_error = e
                    if config.DEBUG:
                        print(f"[DEBUG] Unexpected error: {type(e).__name__}: {e}")
                    time.sleep(config.RETRY_DELAY)

        raise RuntimeError(
            f"Failed to generate search content after {config.MAX_RETRIES} retries: {last_error}"
        )
