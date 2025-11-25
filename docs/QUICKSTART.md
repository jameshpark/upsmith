# QUICKSTART.md - Get Started in 5 Minutes

## For Claude Code: Read This First!

This is a CLI chat agent that recommends restaurants using Google Gemini (free tier).

### Key Files to Create (in order):

```
1. config.py              → API key, settings
2. llm/gemini_client.py   → Gemini wrapper
3. llm/prompts.py         → All prompt templates
4. agent/memory.py        → JSON persistence
5. agent/router.py        → Intent classification
6. tools/base.py          → Base tool class
7. tools/preference_extractor.py → Extract prefs (LLM-powered)
8. tools/restaurant_search.py    → Find restaurants (LLM-powered)
9. agent/core.py          → Main orchestration
10. main.py               → CLI interface
```

### Setup & Run

```bash
# Set your API key
export GEMINI_API_KEY="your_key_here"

# Install dependencies (uses Poetry)
make build

# Run the agent
make run

# Or with debug logging
make debug
```

### Dependencies (managed by Poetry)

- `google-genai` - Google Gemini API client
- `rich` - Terminal formatting
- `python-dotenv` - Environment variable loading

### Core Architecture

```
User Input
    │
    ▼
┌─────────────┐
│ Router      │ ─── Classifies intent (keyword match or LLM)
└─────────────┘
    │
    ├─── RESTAURANT_SEARCH ──▶ RestaurantSearchTool (LLM)
    ├─── PREFERENCE_UPDATE ──▶ PreferenceExtractorTool (LLM)
    ├─── GENERAL_CHAT ───────▶ GeneralChatHandler (LLM)
    ├─── HELP ───────────────▶ Static help text
    └─── QUIT ───────────────▶ Save & exit
    │
    ▼
┌─────────────┐
│ Memory      │ ─── Saves preferences to data/memory.json
└─────────────┘
    │
    ▼
Response (Rich formatted)
```

### The "Intelligence" Layer

What makes this an "agent" vs just an LLM wrapper:

1. **Intent Routing** - Keywords first, LLM fallback only if needed
2. **Memory Injection** - Preferences automatically added to prompts
3. **Tool Coordination** - Multiple LLM-powered tools work together
4. **Context Management** - Maintains conversation history
5. **Smart Caching** - Static responses don't hit API

### Minimal Implementation Checklist

- [ ] Gemini client with retry logic
- [ ] Intent router with keyword shortcuts
- [ ] JSON memory that persists
- [ ] Preference extractor tool (LLM)
- [ ] Restaurant search tool (LLM)
- [ ] CLI with Rich formatting
- [ ] Graceful error handling

### Test It Works

```
$ make run

You: I love spicy Thai food
Agent: Got it! I've noted that you enjoy Thai food and like spicy flavors! 🌶️

You: Find me a restaurant
Agent: Based on your love for spicy Thai food, here are my recommendations:
       🌶️ Pok Pok - Authentic Northern Thai ($$)
       ...

You: quit
Agent: Goodbye! Your preferences have been saved. 🍽️
```

### What Success Looks Like

1. ✅ Starts without errors
2. ✅ Responds to greetings naturally
3. ✅ Learns preferences from conversation
4. ✅ Remembers preferences after restart
5. ✅ Gives personalized restaurant recommendations
6. ✅ Uses only Gemini API (no other providers)
7. ✅ Handles errors gracefully

### Files Reference

| File | See |
|------|-----|
| Full spec | SPECIFICATION.md |
| Code templates | IMPLEMENTATION_GUIDE.md |
| Build order | TODO.md |
| Architecture | ARCHITECTURE.md |
| Prompts | PROMPTS_REFERENCE.md |
| Test cases | TESTING_GUIDE.md |

---

**Now go build it! Start with `config.py` and work through the TODO.md checklist.**
