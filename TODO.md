# TODO.md - Build Checklist for Claude Code

## Instructions for Claude Code

Execute tasks in order. Check off each task as completed. Do not skip ahead.

---

## Phase 1: Project Setup

- [ ] Create project directory structure:
  ```
  restaurant_agent/
  ├── agent/
  ├── tools/
  ├── llm/
  └── data/
  ```

- [ ] Create all `__init__.py` files (can be empty)

- [ ] Create `requirements.txt` with:
  ```
  google-generativeai>=0.3.0
  rich>=13.0.0
  python-dotenv>=1.0.0
  ```

- [ ] Create `config.py` with environment variable handling

---

## Phase 2: LLM Layer

- [ ] Create `llm/gemini_client.py`:
  - GeminiClient class
  - generate() method with retry logic
  - Rate limit handling
  - Singleton pattern

- [ ] Create `llm/prompts.py`:
  - INTENT_CLASSIFIER prompt
  - PREFERENCE_EXTRACTOR prompt
  - RESTAURANT_SEARCH prompt
  - GENERAL_CHAT prompt
  - HELP_MESSAGE static text

---

## Phase 3: Memory System

- [ ] Create `agent/memory.py`:
  - UserPreferences dataclass
  - RestaurantRecord dataclass
  - Memory dataclass
  - MemoryManager class
  - JSON save/load methods
  - update_preferences() method
  - get_preferences_summary() method

- [ ] Test memory by running:
  ```python
  from agent.memory import MemoryManager
  m = MemoryManager()
  m.update_preferences({"cuisines_liked": ["thai"]})
  m.save()
  # Check data/memory.json exists
  ```

---

## Phase 4: Intent Router

- [ ] Create `agent/router.py`:
  - Intent enum (GENERAL_CHAT, RESTAURANT_SEARCH, PREFERENCE_UPDATE, FEEDBACK, HELP, QUIT)
  - IntentRouter class
  - Quick pattern matching for common intents
  - LLM fallback for ambiguous cases
  - classify() method returns (Intent, confidence)

---

## Phase 5: Tools

- [ ] Create `tools/base.py`:
  - ToolResult dataclass
  - BaseTool abstract class

- [ ] Create `tools/preference_extractor.py`:
  - PreferenceExtractorTool class
  - Uses PREFERENCE_EXTRACTOR prompt
  - Parses JSON response
  - Returns structured preferences

- [ ] Create `tools/restaurant_search.py`:
  - RestaurantSearchTool class
  - Uses RESTAURANT_SEARCH prompt
  - Accepts memory context
  - Returns recommendations

---

## Phase 6: Core Agent

- [ ] Create `agent/core.py`:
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

- [ ] Create `main.py`:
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

- [ ] Test general chat:
  ```
  You: Hello!
  Agent: [Should respond conversationally]
  ```

- [ ] Test preference learning:
  ```
  You: I love spicy Thai food and I'm vegetarian
  Agent: [Should acknowledge and save preferences]
  ```

- [ ] Test restaurant search:
  ```
  You: Find me a restaurant
  Agent: [Should use preferences, give personalized results]
  ```

- [ ] Test memory persistence:
  ```
  # Quit and restart
  You: quit
  $ python main.py
  Agent: [Should welcome back and remember preferences]
  ```

- [ ] Test help:
  ```
  You: help
  Agent: [Should show help message]
  ```

---

## Phase 9: Polish

- [ ] Add error handling for all LLM calls
- [ ] Add loading indicators for slow operations
- [ ] Clean up any debug print statements (unless DEBUG=1)
- [ ] Test edge cases (empty input, very long input, special characters)
- [ ] Ensure memory.json is created in data/ directory

---

## Completion Checklist

Final verification:

- [ ] `python main.py` starts without errors
- [ ] Can have a general conversation
- [ ] Learns and remembers preferences
- [ ] Gives personalized restaurant recommendations
- [ ] Memory persists after restart
- [ ] Handles errors gracefully
- [ ] Uses only Gemini API (no other LLM providers)
- [ ] All code is type-hinted
- [ ] All functions have docstrings

---

## Quick Test Script

After building, run this to verify:

```python
# test_quick.py
import os
os.environ["GEMINI_API_KEY"] = "your_key"  # Or set in env

from agent.core import RestaurantAgent

agent = RestaurantAgent()

# Test 1: General chat
response, _ = agent.process("Hello!")
assert len(response) > 0, "No response to greeting"

# Test 2: Preference
response, _ = agent.process("I love spicy food")
assert "spicy" in agent.memory.get_preferences_summary().lower(), "Preference not saved"

# Test 3: Search
response, _ = agent.process("Find me a restaurant")
assert len(response) > 50, "Search response too short"

print("All tests passed! ✓")
```

---

## Notes for Claude Code

1. **Order matters** - Build in the order specified
2. **Test incrementally** - Test each component before moving on
3. **Keep prompts short** - Gemini charges by token
4. **Use DEBUG=1** - For troubleshooting during development
5. **Check memory.json** - Verify data is persisting correctly
6. **Handle rate limits** - Free tier has limits, implement backoff
