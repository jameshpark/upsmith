"""Intent routing with pattern matching and LLM fallback."""

from __future__ import annotations

import re
from enum import Enum
from typing import Tuple

from config import config
from llm.gemini_client import GeminiClient
from llm.prompts import INTENT_CLASSIFIER


class Intent(Enum):
    """Possible user intents."""

    GENERAL_CHAT = "general_chat"
    RESTAURANT_SEARCH = "restaurant_search"
    PREFERENCE_UPDATE = "preference_update"
    FEEDBACK = "feedback"
    HISTORY_QUERY = "history_query"
    WEB_SEARCH = "web_search"
    HELP = "help"
    QUIT = "quit"


# Pattern-based intent matching for quick classification
INTENT_PATTERNS: dict[Intent, list[re.Pattern]] = {
    Intent.QUIT: [
        re.compile(r"^(quit|exit|bye|goodbye|q)$", re.IGNORECASE),
        re.compile(r"^(i('?m| am) (done|leaving|going))$", re.IGNORECASE),
    ],
    Intent.HELP: [
        re.compile(r"^(help|\\?|\?|what can you do)$", re.IGNORECASE),
        re.compile(r"(help me|how do|what do you|can you help)", re.IGNORECASE),
    ],
    Intent.RESTAURANT_SEARCH: [
        re.compile(r"(find|search|recommend|suggest|where|looking for).*(restaurant|place|food|eat|dining)", re.IGNORECASE),
        re.compile(r"(hungry|craving|want to eat|in the mood for)", re.IGNORECASE),
        re.compile(r"(best|good|great).*(restaurant|place|spot)", re.IGNORECASE),
        re.compile(r"(restaurant|place).*(near|around|in|for)", re.IGNORECASE),
    ],
    Intent.PREFERENCE_UPDATE: [
        re.compile(r"(i (love|like|prefer|enjoy|hate|dislike|don'?t like|can'?t eat|am allergic))", re.IGNORECASE),
        re.compile(r"(i'?m|i am) (vegetarian|vegan|pescatarian|gluten[- ]?free)", re.IGNORECASE),
        re.compile(r"(my favorite|i usually|i always|i never)", re.IGNORECASE),
        re.compile(r"(allergic to|intolerant|can'?t have)", re.IGNORECASE),
        re.compile(r"(spicy|mild|budget|upscale|casual|fancy)", re.IGNORECASE),
    ],
    Intent.FEEDBACK: [
        re.compile(r"(i (tried|went|visited|ate at))", re.IGNORECASE),
        re.compile(r"(it was|they were) (great|good|okay|bad|terrible|amazing)", re.IGNORECASE),
        re.compile(r"(loved|hated|enjoyed|didn'?t like) (it|the|that)", re.IGNORECASE),
        re.compile(r"(the food|the restaurant|that place) was", re.IGNORECASE),
    ],
    Intent.HISTORY_QUERY: [
        re.compile(r"(which|what).*(restaurant|place)s?.*(have i|i'?ve|did i).*(been|visit|go|went|try|tried)", re.IGNORECASE),
        re.compile(r"(have i|did i|i'?ve).*(been|visit|go|went|try|tried).*(restaurant|place)", re.IGNORECASE),
        re.compile(r"(my|show|list|what).*(restaurant|dining|visit).*(history|past|previous)", re.IGNORECASE),
        re.compile(r"(where have i|places i'?ve) (been|eaten|visited|tried)", re.IGNORECASE),
        re.compile(r"(what|which).*(you.*)?(recommended|suggested)", re.IGNORECASE),
        re.compile(r"(restaurants?|places?).*(so far|already|before)", re.IGNORECASE),
    ],
    Intent.WEB_SEARCH: [
        # Current events and news
        re.compile(r"(what('?s| is) the|tell me the).*(latest|recent|current|today'?s?).*(news|update|headline)", re.IGNORECASE),
        re.compile(r"(latest|recent|current).*(news|update|headline)", re.IGNORECASE),
        # Who/what questions about people, things, events
        re.compile(r"^(who|what|when|where|why|how) (is|are|was|were|did|does|do|can|will|would|has|have|should)", re.IGNORECASE),
        # Specific topics that need search
        re.compile(r"(weather|forecast|temperature) (in|for|at)", re.IGNORECASE),
        re.compile(r"(stock|price|market).*(today|now|current)", re.IGNORECASE),
        re.compile(r"(score|result|won|lost|beat).*(game|match|championship|super bowl|world cup)", re.IGNORECASE),
        # General knowledge markers
        re.compile(r"(tell me about|explain|describe|define|what does.*mean)", re.IGNORECASE),
    ],
}


class IntentRouter:
    """Routes user input to appropriate handlers using pattern matching and LLM."""

    def __init__(self, llm_client: GeminiClient) -> None:
        """
        Initialize the router.

        Args:
            llm_client: Gemini client for LLM-based classification.
        """
        self._llm = llm_client

    def classify(self, user_input: str) -> Tuple[Intent, float]:
        """
        Classify user intent with confidence score.

        Uses quick pattern matching first, falls back to LLM for ambiguous cases.

        Args:
            user_input: The user's message.

        Returns:
            Tuple of (Intent, confidence_score).
        """
        user_input = user_input.strip()

        if not user_input:
            return Intent.GENERAL_CHAT, 0.0

        # Quick pattern matching first
        intent, confidence = self._pattern_match(user_input)
        if confidence >= 0.8:
            if config.DEBUG:
                print(f"[DEBUG] Pattern matched: {intent.value} ({confidence:.2f})")
            return intent, confidence

        # LLM fallback for ambiguous cases
        return self._llm_classify(user_input)

    def _pattern_match(self, user_input: str) -> Tuple[Intent, float]:
        """
        Quick pattern-based classification.

        Args:
            user_input: The user's message.

        Returns:
            Tuple of (Intent, confidence_score).
        """
        for intent, patterns in INTENT_PATTERNS.items():
            for pattern in patterns:
                if pattern.search(user_input):
                    # Higher confidence for exact matches, lower for partial
                    confidence = 0.95 if pattern.fullmatch(user_input) else 0.85
                    return intent, confidence

        # Default to general chat with low confidence
        return Intent.GENERAL_CHAT, 0.5

    def _llm_classify(self, user_input: str) -> Tuple[Intent, float]:
        """
        Use LLM for intent classification.

        Args:
            user_input: The user's message.

        Returns:
            Tuple of (Intent, confidence_score).
        """
        try:
            prompt = INTENT_CLASSIFIER.format(user_input=user_input)
            response = self._llm.generate(
                prompt=prompt,
                temperature=0.1,  # Low temperature for consistent classification
                max_output_tokens=50,
            )

            # Parse the response
            intent_str = response.strip().upper()

            # Map to Intent enum
            intent_map = {
                "GENERAL_CHAT": Intent.GENERAL_CHAT,
                "RESTAURANT_SEARCH": Intent.RESTAURANT_SEARCH,
                "PREFERENCE_UPDATE": Intent.PREFERENCE_UPDATE,
                "FEEDBACK": Intent.FEEDBACK,
                "HISTORY_QUERY": Intent.HISTORY_QUERY,
                "WEB_SEARCH": Intent.WEB_SEARCH,
                "HELP": Intent.HELP,
                "QUIT": Intent.QUIT,
            }

            intent = intent_map.get(intent_str, Intent.GENERAL_CHAT)
            confidence = 0.75  # LLM classification has moderate confidence

            if config.DEBUG:
                print(f"[DEBUG] LLM classified: {intent.value} ({confidence:.2f})")

            return intent, confidence

        except Exception as e:
            if config.DEBUG:
                print(f"[DEBUG] LLM classification failed: {e}")
            # Fallback to general chat on error
            return Intent.GENERAL_CHAT, 0.3
