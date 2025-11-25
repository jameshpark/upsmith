# Restaurant Agent - Documentation Package

## For Claude Code

This documentation package contains everything needed to build a Python CLI chat agent with persistent memory and restaurant recommendation capabilities, powered by Google Gemini (free tier).

---

## 📁 Documentation Files

| File | Purpose | Read When |
|------|---------|-----------|
| **CLAUDE.md** | Project context for Claude Code | **First!** |
| **QUICKSTART.md** | 5-minute overview | Quick reference |
| **SPECIFICATION.md** | Full requirements & examples | Understanding scope |
| **ARCHITECTURE.md** | System design & diagrams | Planning implementation |
| **IMPLEMENTATION_GUIDE.md** | Step-by-step code templates | **During build** |
| **TODO.md** | Checklist to follow | **During build** |
| **PROMPTS_REFERENCE.md** | All prompt templates | Writing LLM prompts |
| **TESTING_GUIDE.md** | Test scenarios | After building |

---

## 🚀 Build Instructions

### 1. Read First
```
Read: CLAUDE.md
Read: QUICKSTART.md
```

### 2. Setup Project
```bash
# Set your API key
export GEMINI_API_KEY="your_key_here"

# Install dependencies
make build

# Run the agent
make run
```

### 3. Available Commands
```bash
make help      # Show all available commands
make build     # Install dependencies via Poetry
make run       # Run the restaurant agent
make debug     # Run with debug logging enabled
make test      # Run tests
make clean     # Remove build artifacts
```

### 4. Build Components
Follow `TODO.md` checklist, referencing `IMPLEMENTATION_GUIDE.md` for code templates.

### 5. Test
Follow `TESTING_GUIDE.md` scenarios.

---

## 📋 Requirements Summary

- **Language:** Python 3.10+
- **LLM:** Google Gemini free tier only
- **Interface:** CLI (text-only, no web UI)
- **Persistence:** JSON file
- **Features:**
  - General conversation
  - Learn user preferences
  - Personalized restaurant recommendations
  - Memory across sessions

---

## ⚠️ Critical Constraints

1. **ONLY use Google Gemini** - No OpenAI, Anthropic, etc.
2. **CLI only** - No web interface
3. **No heavy frameworks** - No LangChain, LlamaIndex
4. **Minimize API calls** - Use keyword matching, caching
5. **Must persist memory** - JSON file survives restarts

---

## 🏗️ Architecture Overview

```
main.py (CLI)
    │
    ▼
agent/core.py (Orchestration)
    │
    ├── agent/router.py (Intent classification)
    ├── agent/memory.py (Persistence)
    │
    ├── tools/preference_extractor.py (LLM tool)
    └── tools/restaurant_search.py (LLM tool)
            │
            ▼
        llm/gemini_client.py (API wrapper)
            │
            ▼
        Google Gemini API
```

---

## ✅ Success Criteria

The built agent should:

1. Start without errors
2. Respond naturally to greetings
3. Learn preferences from conversation
4. Remember preferences after restart
5. Give personalized restaurant recommendations
6. Handle errors gracefully
7. Use only Gemini free tier

---

## 📞 Support

If stuck, refer to:
- `IMPLEMENTATION_GUIDE.md` for code templates
- `PROMPTS_REFERENCE.md` for prompt issues
- `TESTING_GUIDE.md` for debugging

---

*Generated for UpSmith Technical Assessment*
