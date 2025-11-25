# TODO.md - Build Checklist for Claude Code

## Instructions for Claude Code

Execute tasks in order. Check off each task as completed. Do not skip ahead.

---

## Phase 1: Project Setup

- [x] Create project directory structure:
  ```
  restaurant_agent/
  ├── agent/
  ├── tools/
  ├── llm/
  └── data/
  ```

- [x] Create all `__init__.py` files (can be empty)

- [x] Create `pyproject.toml` with Poetry (using Python 3.12.12):
  ```toml
  [tool.poetry.dependencies]
  python = "^3.12.12"
  google-genai = "^1.0.0"
  rich = "^13.0.0"
  python-dotenv = "^1.0.0"
  ```

- [x] Create `config.py` with environment variable handling

---

## Phase 2: LLM Layer

- [x] Create `llm/gemini_client.py`:
  - GeminiClient class
  - generate() method with retry logic
  - Rate limit handling
  - Singleton pattern

- [x] Create `llm/prompts.py`:
  - INTENT_CLASSIFIER prompt
  - PREFERENCE_EXTRACTOR prompt
  - RESTAURANT_SEARCH prompt
  - GENERAL_CHAT prompt
  - HELP_MESSAGE static text

---

## Phase 3: Memory System

- [x] Create `agent/memory.py`:
  - UserPreferences dataclass
  - RestaurantRecord dataclass
  - Memory dataclass
  - MemoryManager class
  - JSON save/load methods
  - update_preferences() method
  - get_preferences_summary() method

- [x] Test memory by running:
  ```python
  from agent.memory import MemoryManager
  m = MemoryManager()
  m.update_preferences({"cuisines_liked": ["thai"]})
  m.save()
  # Check data/memory.json exists
  ```

---

## Phase 4: Intent Router

- [x] Create `agent/router.py`:
  - Intent enum (GENERAL_CHAT, RESTAURANT_SEARCH, PREFERENCE_UPDATE, FEEDBACK, HELP, QUIT)
  - IntentRouter class
  - Quick pattern matching for common intents
  - LLM fallback for ambiguous cases
  - classify() method returns (Intent, confidence)

---

## Phase 5: Tools

- [x] Create `tools/base.py`:
  - ToolResult dataclass
  - BaseTool abstract class

- [x] Create `tools/preference_extractor.py`:
  - PreferenceExtractorTool class
  - Uses PREFERENCE_EXTRACTOR prompt
  - Parses JSON response
  - Returns structured preferences

- [x] Create `tools/restaurant_search.py`:
  - RestaurantSearchTool class
  - Uses RESTAURANT_SEARCH prompt
  - Accepts memory context
  - Returns recommendations

---

## Phase 6: Core Agent

- [x] Create `agent/core.py`:
  - RestaurantAgent class
  - Initialize all components
  - process() method for main routing
  - _handle_preference_update() method
  - _handle_restaurant_search() method
  - _handle_feedback() method
  - _handle_general_chat() method
  - get_welcome_message() method

---

## Phase 7: CLI Interface

- [x] Create `main.py`:
  - Import all components
  - Config validation
  - Rich console setup
  - Welcome banner
  - Main input loop
  - Loading indicators
  - Graceful exit handling
  - Error handling

---

## Phase 8: Testing

- [x] Test general chat:
  ```
  You: Hello!
  Agent: [Should respond conversationally]
  ```

- [x] Test preference learning:
  ```
  You: I love spicy Thai food and I'm vegetarian
  Agent: [Should acknowledge and save preferences]
  ```

- [x] Test restaurant search:
  ```
  You: Find me a restaurant
  Agent: [Should use preferences, give personalized results]
  ```

- [x] Test memory persistence:
  ```
  # Quit and restart
  You: quit
  $ python main.py
  Agent: [Should welcome back and remember preferences]
  ```

- [x] Test help:
  ```
  You: help
  Agent: [Should show help message]
  ```

---

## Phase 9: Polish

- [x] Add error handling for all LLM calls
- [x] Add loading indicators for slow operations
- [x] Clean up any debug print statements (unless DEBUG=1)
- [x] Test edge cases (empty input, very long input, special characters)
- [x] Ensure memory.json is created in data/ directory

---

## Completion Checklist

Final verification:

- [x] `poetry run python main.py` starts without errors
- [x] Can have a general conversation
- [x] Learns and remembers preferences
- [x] Gives personalized restaurant recommendations
- [x] Memory persists after restart
- [x] Handles errors gracefully
- [x] Uses only Gemini API (no other LLM providers)
- [x] All code is type-hinted
- [x] All functions have docstrings

---

## Quick Test Script

After building, run this to verify:

```bash
cd restaurant_agent
GEMINI_API_KEY=your_key poetry run python test_quick.py
```

---

## Notes for Claude Code

1. **Order matters** - Build in the order specified
2. **Test incrementally** - Test each component before moving on
3. **Keep prompts short** - Gemini charges by token
4. **Use DEBUG=1** - For troubleshooting during development
5. **Check memory.json** - Verify data is persisting correctly
6. **Handle rate limits** - Free tier has limits, implement backoff
