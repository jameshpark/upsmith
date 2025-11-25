# TESTING_GUIDE.md - Test Scenarios and Verification

## Quick Smoke Test

After building, run these commands to verify basic functionality:

```bash
# Set API key
export GEMINI_API_KEY="your_key_here"

# Install dependencies
make build

# Start agent
make run

# Or with debug logging for troubleshooting
make debug
```

Then test each scenario below.

---

## Test Scenario 1: Basic Startup

**Input:** Start the application

**Expected:**
- Welcome banner displays
- No error messages
- Personalized welcome if returning user

**Pass Criteria:**
```
╭──────────────────────────────────────────────────────────╮
│  🍽️  Restaurant Recommendation Agent                     │
│  Type 'help' for commands, 'quit' to exit               │
╰──────────────────────────────────────────────────────────╯
```

---

## Test Scenario 2: Help Command

**Input:** `help`

**Expected:**
- Shows list of capabilities
- No LLM call made (static response)
- Returns quickly

**Pass Criteria:** Response contains:
- "Find Restaurants"
- "Remember Your Preferences"
- "Learn From Feedback"

---

## Test Scenario 3: General Greeting

**Input:** `Hi there!` or `Hello!`

**Expected:**
- Friendly conversational response
- Mentions restaurant recommendation capability
- 2-4 sentences

**Pass Criteria:**
- Response is conversational
- Response length: 20-100 words
- No errors

---

## Test Scenario 4: Preference Learning - Cuisine

**Input:** `I love spicy Thai food`

**Expected:**
- Acknowledges the preference
- Saves to memory

**Pass Criteria:**
- Response mentions "Thai" and/or "spicy"
- After quit, check `data/memory.json`:
```json
{
  "preferences": {
    "cuisines_liked": ["thai"],
    "spice_tolerance": "high"
  }
}
```

---

## Test Scenario 5: Preference Learning - Dietary

**Input:** `I'm vegetarian and allergic to nuts`

**Expected:**
- Acknowledges dietary restrictions
- Saves to memory

**Pass Criteria:**
- Response confirms understanding
- Memory contains:
```json
{
  "dietary_restrictions": ["vegetarian", "nut allergy"]
}
```

---

## Test Scenario 6: Restaurant Search - Basic

**Input:** `Find me a restaurant`

**Expected:**
- Uses saved preferences
- Provides 3-5 recommendations
- Includes price indicators

**Pass Criteria:**
- Lists at least 3 restaurants
- Each has name and description
- Personalized based on preferences

---

## Test Scenario 7: Restaurant Search - Specific

**Input:** `I want Italian food for a date night, nothing too expensive`

**Expected:**
- Filters by Italian cuisine
- Considers romantic/date atmosphere
- Moderate price range ($$)

**Pass Criteria:**
- Recommendations are Italian
- Price range is $$ (not $$$$ or $)
- Mentions ambiance/atmosphere

---

## Test Scenario 8: Memory Persistence

**Steps:**
1. Input: `I love Mexican food`
2. Input: `quit`
3. Restart: `make run`
4. Input: `What do I like?` or `Find me a restaurant`

**Expected:**
- Welcome back message
- Remembers Mexican preference
- Uses preference in recommendations

**Pass Criteria:**
- Session count increases in memory.json
- Welcome message mentions saved preferences
- Recommendations include Mexican options

---

## Test Scenario 9: Feedback Handling

**Input:** `I went to Chipotle and loved it!`

**Expected:**
- Positive acknowledgment
- (Optional) Saves to restaurant history

**Pass Criteria:**
- Response is positive
- Mentions remembering for future

---

## Test Scenario 10: Error Handling - Empty Input

**Input:** `` (just press enter)

**Expected:**
- No crash
- Either prompts again or asks for input

**Pass Criteria:**
- Application continues running
- No traceback shown

---

## Test Scenario 11: Error Handling - Long Input

**Input:** A very long message (500+ characters)

**Expected:**
- Processes normally
- May truncate internally but doesn't crash

**Pass Criteria:**
- Gets a response
- No timeout or error

---

## Test Scenario 12: Quit and Save

**Input:** `quit` or `exit` or `bye`

**Expected:**
- Saves memory
- Goodbye message
- Clean exit

**Pass Criteria:**
- Shows goodbye message
- `data/memory.json` is updated
- Exit code 0

---

## Automated Test Script

Create `test_agent.py`:

```python
"""Automated tests for restaurant agent."""
import os
import json
import tempfile

# Set test API key
os.environ["GEMINI_API_KEY"] = os.environ.get("GEMINI_API_KEY", "test_key")

def test_memory_system():
    """Test memory save/load."""
    from agent.memory import MemoryManager
    
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
        temp_path = f.name
    
    try:
        # Create and save
        mgr = MemoryManager(temp_path)
        mgr.update_preferences({"cuisines_liked": ["thai"]})
        mgr.save()
        
        # Load and verify
        mgr2 = MemoryManager(temp_path)
        assert "thai" in mgr2.memory.preferences.cuisines_liked
        print("✓ Memory system works")
    finally:
        os.unlink(temp_path)


def test_intent_router():
    """Test intent classification."""
    from agent.router import IntentRouter, Intent
    
    router = IntentRouter()
    
    # Test quick patterns
    intent, _ = router.classify("quit")
    assert intent == Intent.QUIT
    
    intent, _ = router.classify("help")
    assert intent == Intent.HELP
    
    # Test keyword detection
    intent, _ = router.classify("Find me a restaurant")
    assert intent == Intent.RESTAURANT_SEARCH
    
    intent, _ = router.classify("I love pizza")
    assert intent == Intent.PREFERENCE_UPDATE
    
    print("✓ Intent router works")


def test_preference_extraction():
    """Test preference tool."""
    from tools.preference_extractor import PreferenceExtractorTool
    
    tool = PreferenceExtractorTool()
    result = tool.execute(
        {"message": "I love spicy Thai food and I'm vegetarian"},
        {}
    )
    
    assert result.success
    assert "cuisines_liked" in result.data or "spice_tolerance" in result.data
    print("✓ Preference extractor works")


def test_restaurant_search():
    """Test restaurant search tool."""
    from tools.restaurant_search import RestaurantSearchTool
    
    tool = RestaurantSearchTool()
    result = tool.execute(
        {"query": "Italian restaurant"},
        {"preferences": "Likes Italian", "history": "None"}
    )
    
    assert result.success
    assert len(result.data.get("recommendations", "")) > 50
    print("✓ Restaurant search works")


def run_all_tests():
    """Run all tests."""
    print("\n🧪 Running tests...\n")
    
    test_memory_system()
    test_intent_router()
    
    # Only run LLM tests if API key is real
    if os.environ.get("GEMINI_API_KEY") != "test_key":
        test_preference_extraction()
        test_restaurant_search()
    else:
        print("⚠ Skipping LLM tests (no API key)")
    
    print("\n✅ All tests passed!\n")


if __name__ == "__main__":
    run_all_tests()
```

Run with:
```bash
export GEMINI_API_KEY="your_real_key"
make test
# Or: cd src && poetry run python test_agent.py
```

---

## Performance Benchmarks

Target metrics:

| Metric | Target | Measured |
|--------|--------|----------|
| Startup time | < 2s | ___ |
| Greeting response | < 3s | ___ |
| Preference extraction | < 4s | ___ |
| Restaurant search | < 6s | ___ |
| Memory save | < 100ms | ___ |

---

## Common Failures

| Symptom | Likely Cause | Fix |
|---------|--------------|-----|
| "API key error" | GEMINI_API_KEY not set | Export environment variable |
| Slow responses | Rate limiting | Add delays, reduce calls |
| JSON parse error | Malformed LLM output | Improve prompt, add error handling |
| Memory not persisting | data/ directory missing | Create directory |
| Import errors | Missing __init__.py | Add empty __init__.py files |
