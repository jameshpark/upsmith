# Restaurant Agent

A CLI chat agent with persistent memory and restaurant recommendations, powered by Google Gemini.

## Quick Start

```bash
# 1. Add your Gemini API key to .env at project root
echo 'GEMINI_API_KEY=your_key_here' > .env

# 2. Build and run
make build run
```

Get a free API key at [aistudio.google.com](https://aistudio.google.com/app/apikey)

## What It Does

- **Chat naturally** - General conversation with memory
- **Learn preferences** - Remembers what you like ("I love spicy Thai food")
- **Recommend restaurants** - Personalized suggestions based on your preferences
- **Persist across sessions** - Memory survives restarts (stored in JSON for simplicity/demo purposes)

## How It Works

The agent uses an intelligent planning and execution pipeline to handle user requests. Here's the flow from input to output:

```
┌──────────────────────────────────────────────────────────────────────────┐
│                           USER INPUT                                     │
└──────────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
┌──────────────────────────────────────────────────────────────────────────┐
│  1. CONTEXT BUILDING                                                     │
│     • Load user preferences from memory                                  │
│     • Retrieve recent conversation history                               │
│     • Build context summary for the LLM                                  │
└──────────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
┌──────────────────────────────────────────────────────────────────────────┐
│  2. ACTION PLANNING (ActionPlanner)                                      │
│     • Quick pattern matching for simple requests (help, quit, etc.)      │
│     • LLM-based planning for complex/multi-faceted inputs                │
│     • Creates ActionPlan with one or more actions to execute             │
│     • Supports: preference_update, restaurant_search, general_chat,      │
│       feedback, history_query, web_search, help, quit                    │
└──────────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
┌──────────────────────────────────────────────────────────────────────────┐
│  3. PLAN EXECUTION                                                       │
│     For each action in the plan:                                         │
│     • Report status to user ("Searching for restaurants...")             │
│     • Execute the appropriate tool/handler                               │
│     • Collect results                                                    │
│                                                                          │
│     Available Tools:                                                     │
│     • PreferenceExtractor - Extracts food preferences from conversation  │
│     • RestaurantSearch - Finds restaurants using Gemini's knowledge      │
│     • WebSearch - Searches the web for real-time information             │
└──────────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
┌──────────────────────────────────────────────────────────────────────────┐
│  4. RESPONSE AGGREGATION                                                 │
│     • Single action: return result directly                              │
│     • Multiple actions: combine results into coherent response           │
│     • Filter out noise (short acknowledgments like "OK", "Done")         │
└──────────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
┌──────────────────────────────────────────────────────────────────────────┐
│  5. MEMORY UPDATE                                                        │
│     • Save conversation turn (user message + agent response)             │
│     • Extract and store key facts from conversation                      │
│     • Update user preferences if new ones were detected                  │
│     • Persist to JSON file for cross-session retention                   │
└──────────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                          RESPONSE TO USER                                │
└──────────────────────────────────────────────────────────────────────────┘
```

### Example Flow

**User says:** "I love spicy Thai food, can you recommend a good restaurant?"

1. **Context Building**: Agent loads any existing preferences (maybe user previously mentioned they're vegetarian)

2. **Planning**: The LLM planner recognizes this is a multi-faceted request:
   - Action 1: `PREFERENCE_UPDATE` - "spicy Thai food" should be saved
   - Action 2: `RESTAURANT_SEARCH` - find Thai restaurants

3. **Execution**:
   - `PreferenceExtractorTool` extracts: cuisine=Thai, spice_level=spicy
   - `RestaurantSearchTool` queries Gemini for spicy Thai restaurants, incorporating saved preferences

4. **Aggregation**: Combines the preference acknowledgment with restaurant recommendations

5. **Memory Update**: Saves "spicy Thai food" preference + conversation turn

6. **Response**: "I've noted that you love spicy Thai food! Based on your preferences, here are some recommendations..."

### Multi-Tool Execution

The agent can execute multiple tools in a single request. For example:

- "I went to Siam Garden last week and it was amazing" triggers:
  - `FEEDBACK` action to record the positive experience
  - `PREFERENCE_UPDATE` to note Thai cuisine preference

- "What Italian restaurants have I been to?" triggers:
  - `HISTORY_QUERY` to search past restaurant visits

## Project Structure

```
src/
├── main.py              # CLI entry point
├── agent/
│   ├── core.py          # Main orchestration
│   ├── router.py        # Intent classification
│   └── memory.py        # JSON-based persistence
├── tools/
│   ├── preference_extractor.py
│   ├── restaurant_search.py
│   └── recommendation.py
└── llm/
    ├── gemini_client.py # Gemini API wrapper
    └── prompts.py       # Prompt templates
```

## Commands

```bash
make build    # Install dependencies (Poetry)
make run      # Run the agent
make debug    # Run with verbose logging
make test     # Run tests
make help     # Show all commands
```

## Requirements

- Python 3.10+
- [Poetry](https://python-poetry.org/) for dependency management
- Google Gemini API key (free tier)

## Documentation

For deeper details, see the `docs/` folder:
- `ARCHITECTURE.md` - System design
- `SPECIFICATION.md` - Full requirements
- `TESTING_GUIDE.md` - Test scenarios
