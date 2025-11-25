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
