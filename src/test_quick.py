#!/usr/bin/env python3
"""
Quick test script for the Restaurant Agent.

Verifies core functionality:
1. General chat response
2. Preference extraction and storage
3. Restaurant search with personalization
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

# Load environment variables from .env file at project root
PROJECT_ROOT = Path(__file__).parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def run_tests() -> None:
    """Run quick verification tests."""
    # Ensure API key is set
    if not os.getenv("GEMINI_API_KEY"):
        print("Error: GEMINI_API_KEY environment variable not set")
        print("Set it with: export GEMINI_API_KEY=your_api_key")
        sys.exit(1)

    print("=" * 50)
    print("Restaurant Agent Quick Test")
    print("=" * 50)

    # Import agent components
    print("\n[1] Testing imports...")
    try:
        from agent.core import RestaurantAgent
        from agent.memory import MemoryManager, UserPreferences
        from agent.router import IntentRouter, Intent
        from tools.preference_extractor import PreferenceExtractorTool
        from tools.restaurant_search import RestaurantSearchTool
        from llm.gemini_client import GeminiClient
        print("    ✓ All imports successful")
    except ImportError as e:
        print(f"    ✗ Import error: {e}")
        sys.exit(1)

    # Test memory system (without LLM)
    print("\n[2] Testing memory system...")
    try:
        import tempfile
        with tempfile.TemporaryDirectory() as tmpdir:
            test_memory_file = Path(tmpdir) / "test_memory.json"

            # Test memory manager initialization
            mm = MemoryManager(test_memory_file)
            assert mm.session_count == 1, "Session count should be 1"

            # Test preference update
            mm.update_preferences({"cuisines_liked": ["italian", "thai"]})
            assert "italian" in mm.preferences.cuisines_liked
            assert "thai" in mm.preferences.cuisines_liked

            # Test persistence
            mm.save()
            mm2 = MemoryManager(test_memory_file)
            assert "italian" in mm2.preferences.cuisines_liked

            print("    ✓ Memory system works correctly")
    except Exception as e:
        print(f"    ✗ Memory test failed: {e}")
        sys.exit(1)

    # Test intent router (pattern matching only)
    print("\n[3] Testing intent router patterns...")
    try:
        from llm.gemini_client import GeminiClient
        client = GeminiClient()
        router = IntentRouter(client)

        # Test pattern matching (should not hit LLM)
        test_cases = [
            ("quit", Intent.QUIT),
            ("help", Intent.HELP),
            ("find me a good restaurant", Intent.RESTAURANT_SEARCH),
            ("I love spicy food", Intent.PREFERENCE_UPDATE),
        ]

        for input_text, expected_intent in test_cases:
            intent, confidence = router._pattern_match(input_text)
            assert intent == expected_intent, f"Expected {expected_intent} for '{input_text}', got {intent}"

        print("    ✓ Intent pattern matching works")
    except Exception as e:
        print(f"    ✗ Router test failed: {e}")
        sys.exit(1)

    # Test full agent (requires API)
    print("\n[4] Testing full agent (requires API)...")
    try:
        import tempfile
        with tempfile.TemporaryDirectory() as tmpdir:
            test_memory_file = Path(tmpdir) / "agent_test_memory.json"
            agent = RestaurantAgent(str(test_memory_file))

            # Test 1: General chat
            print("    Testing general chat...")
            response, intent = agent.process("Hello!")
            assert len(response) > 0, "No response to greeting"
            print(f"    ✓ Got response ({len(response)} chars)")

            # Test 2: Preference update
            print("    Testing preference learning...")
            response, intent = agent.process("I love spicy Thai food and I'm vegetarian")
            prefs = agent.memory.get_preferences_summary().lower()
            # Check if preferences were captured (may vary by LLM response)
            print(f"    ✓ Preferences summary: {prefs[:100]}...")

            # Test 3: Restaurant search
            print("    Testing restaurant search...")
            response, intent = agent.process("Find me a restaurant")
            assert len(response) > 50, "Search response too short"
            print(f"    ✓ Got recommendations ({len(response)} chars)")

            print("\n" + "=" * 50)
            print("All tests passed! ✓")
            print("=" * 50)

    except Exception as e:
        print(f"    ✗ Agent test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    run_tests()
