# CLAUDE.md - Restaurant Agent Project

## Project Overview

Build a Python CLI chat agent with persistent memory and specialized restaurant recommendation capabilities, powered by Google Gemini free tier.

## Critical Constraints

- **LLM Provider**: Google Gemini ONLY (free tier)
- **Preferred Model**: `gemini-2.0-flash-exp` (fastest, free)
- **Fallback Model**: `gemini-1.5-flash` (if 2.0 unavailable)
- **Language**: Python 3.10+
- **Interface**: CLI text-only (no web UI)
- **Build Time Target**: 2-6 hours equivalent complexity

## Architecture Summary

```
User Input → Intent Router → [General Chat | Tool Dispatcher] → Response
                                      ↓
                              Tool Execution (LLM-powered)
                                      ↓
                              Memory Update → Persist to JSON
```

## File Structure

```
src/
├── main.py                 # Entry point, CLI loop
├── agent/
│   ├── __init__.py
│   ├── core.py             # Main agent orchestration
│   ├── router.py           # Intent classification
│   └── memory.py           # Persistent memory system
├── tools/
│   ├── __init__.py
│   ├── base.py             # Base tool class
│   ├── restaurant_search.py    # LLM-powered restaurant finder
│   ├── preference_extractor.py # LLM-powered preference extraction
│   └── recommendation.py       # Personalized recommendations
├── llm/
│   ├── __init__.py
│   ├── gemini_client.py    # Gemini API wrapper
│   └── prompts.py          # All prompt templates
├── config.py               # Configuration
├── pyproject.toml          # Poetry dependencies
└── data/
    └── memory.json         # Persistent memory storage
```

## Key Commands

```bash
# Install dependencies (from src/ directory)
cd src && poetry install

# Run the agent
poetry run python main.py

# Run with debug logging
DEBUG=1 poetry run python main.py
```

## Implementation Order

1. `config.py` - API key handling, model settings
2. `llm/gemini_client.py` - Gemini wrapper with retry logic
3. `llm/prompts.py` - All prompt templates
4. `agent/memory.py` - JSON-based persistent memory
5. `agent/router.py` - Intent classification (cheap LLM call)
6. `tools/base.py` - Abstract base tool
7. `tools/preference_extractor.py` - Extract user prefs from text
8. `tools/restaurant_search.py` - Find restaurants (uses Gemini's knowledge)
9. `tools/recommendation.py` - Personalized recommendations
10. `agent/core.py` - Main orchestration logic
11. `main.py` - CLI interface with Rich

## Code Style

- Use type hints everywhere
- Docstrings for all public functions
- Keep functions small and focused
- Use dataclasses for structured data
- Handle errors gracefully with user-friendly messages

## Testing Manually

After building, test these scenarios:
1. "Hi, how are you?" → General chat response
2. "I love spicy Thai food" → Should extract and remember preference
3. "Recommend a restaurant" → Should use memory for personalization
4. "Find Italian restaurants near downtown" → Restaurant search tool
5. Exit and restart → Memory should persist

## Environment Variables

```bash
GEMINI_API_KEY=your_api_key_here
DEBUG=0  # Set to 1 for verbose logging
```

## DO NOT

- Do NOT use OpenAI, Anthropic, or other paid APIs
- Do NOT build a web UI - CLI only
- Do NOT use frameworks like LangChain or LlamaIndex (too heavy)
- Do NOT make unnecessary LLM calls - cache and batch where possible
- Do NOT store API keys in code

## MUST DO

- MUST use Google Gemini free tier models only
- MUST persist memory to JSON file between sessions
- MUST have at least one LLM-powered tool
- MUST show "thinking" or status during longer operations
- MUST handle API errors gracefully
- MUST work offline for cached responses where possible
