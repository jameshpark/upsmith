# ARCHITECTURE.md - System Architecture

## High-Level Architecture

```mermaid
flowchart TB
    subgraph CLI["CLI Interface (main.py)"]
        INPUT[User Input]
        OUTPUT[Response Display]
    end

    subgraph AGENT["Agent Core (agent/core.py)"]
        ROUTER[Intent Router]
        ORCHESTRATOR[Orchestrator]
    end

    subgraph TOOLS["Tools (LLM-Powered)"]
        PREF[Preference Extractor]
        SEARCH[Restaurant Search]
    end

    subgraph LLM["LLM Layer"]
        GEMINI[Gemini Client]
        PROMPTS[Prompt Templates]
    end

    subgraph STORAGE["Persistence"]
        MEMORY[Memory Manager]
        JSON[(memory.json)]
    end

    INPUT --> ROUTER
    ROUTER --> ORCHESTRATOR
    ORCHESTRATOR --> PREF
    ORCHESTRATOR --> SEARCH
    ORCHESTRATOR --> GEMINI
    PREF --> GEMINI
    SEARCH --> GEMINI
    GEMINI --> PROMPTS
    ORCHESTRATOR --> MEMORY
    MEMORY --> JSON
    ORCHESTRATOR --> OUTPUT
```

## Component Details

### 1. CLI Interface (`main.py`)
```
┌─────────────────────────────────────────┐
│  Rich Console                           │
├─────────────────────────────────────────┤
│  • Welcome banner                       │
│  • Input prompt with styling            │
│  • Loading spinner during processing    │
│  • Markdown response rendering          │
│  • Error display                        │
└─────────────────────────────────────────┘
```

### 2. Intent Router (`agent/router.py`)
```
┌─────────────────────────────────────────┐
│  Intent Classification                  │
├─────────────────────────────────────────┤
│  1. Quick Pattern Match (no LLM)        │
│     • "quit" → QUIT                     │
│     • "help" → HELP                     │
│                                         │
│  2. Keyword Detection (no LLM)          │
│     • "restaurant" → RESTAURANT_SEARCH  │
│     • "I like" → PREFERENCE_UPDATE      │
│                                         │
│  3. LLM Classification (fallback)       │
│     • Ambiguous messages                │
│     • Short/simple prompt               │
└─────────────────────────────────────────┘
```

### 3. Memory System (`agent/memory.py`)
```
┌─────────────────────────────────────────┐
│  Memory (Root Level)                    │
├─────────────────────────────────────────┤
│  version: str                           │
│  created_at: str                        │
│  updated_at: str                        │
│  user_name: str | null                  │
│  session_count: int                     │
├─────────────────────────────────────────┤
│  UserPreferences                        │
│  ├── cuisines_liked: []                 │
│  ├── cuisines_disliked: []              │
│  ├── dietary_restrictions: []           │
│  ├── price_preference: str | null       │
│  ├── location: str | null               │
│  ├── atmosphere: []                     │
│  └── spice_tolerance: str | null        │
├─────────────────────────────────────────┤
│  RestaurantRecord[]                     │
│  └── [{name, cuisine, recommended_on,   │
│        user_feedback, notes}]           │
├─────────────────────────────────────────┤
│  ConversationHistory                    │
│  ├── recent_turns: ConversationTurn[]   │
│  │   └── {timestamp, user_message,      │
│  │        agent_response, intent}       │
│  ├── session_summary: str               │
│  ├── key_facts: []                      │
│  └── total_turns: int                   │
└─────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  data/memory.json                       │
└─────────────────────────────────────────┘
```

### 4. Tools
```
┌─────────────────────────────────────────┐
│  PreferenceExtractorTool                │
├─────────────────────────────────────────┤
│  Input: User message                    │
│  Process: LLM extracts structured prefs │
│  Output: {cuisines, dietary, price...}  │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────┐
│  RestaurantSearchTool                   │
├─────────────────────────────────────────┤
│  Input: Query + Memory context          │
│  Process: LLM generates recommendations │
│  Output: Formatted restaurant list      │
└─────────────────────────────────────────┘
```

### 5. LLM Layer (`llm/`)
```
┌─────────────────────────────────────────┐
│  GeminiClient                           │
├─────────────────────────────────────────┤
│  • API configuration                    │
│  • Retry logic with exponential backoff │
│  • Rate limit handling                  │
│  • Request counting                     │
│  • Error wrapping                       │
└─────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  Google Gemini API                      │
│  Model: gemini-2.0-flash-exp            │
└─────────────────────────────────────────┘
```

## Request Flow Examples

### Example 1: "I love spicy Thai food"
```
User Input: "I love spicy Thai food"
     │
     ▼
┌─ Router ────────────────────────────────┐
│ Keyword "love" detected                 │
│ → Intent: PREFERENCE_UPDATE             │
└─────────────────────────────────────────┘
     │
     ▼
┌─ PreferenceExtractorTool ───────────────┐
│ LLM Call #1:                            │
│ Extract: {cuisines_liked: ["thai"],     │
│           spice_tolerance: "high"}      │
└─────────────────────────────────────────┘
     │
     ▼
┌─ MemoryManager ─────────────────────────┐
│ Update preferences in memory            │
│ Save to data/memory.json                │
└─────────────────────────────────────────┘
     │
     ▼
Response: "Got it! I've noted that you enjoy 
Thai food and like high spice levels!"

Total LLM Calls: 1
```

### Example 2: "Find me a restaurant"
```
User Input: "Find me a restaurant"
     │
     ▼
┌─ Router ────────────────────────────────┐
│ Keyword "restaurant" detected           │
│ → Intent: RESTAURANT_SEARCH             │
└─────────────────────────────────────────┘
     │
     ▼
┌─ MemoryManager ─────────────────────────┐
│ Load: preferences = "Likes: thai;       │
│        Spice: high"                     │
│ Load: history = "No previous recs"      │
└─────────────────────────────────────────┘
     │
     ▼
┌─ RestaurantSearchTool ──────────────────┐
│ LLM Call #1:                            │
│ Prompt includes preferences + query     │
│ Response: 3-5 restaurant recommendations│
└─────────────────────────────────────────┘
     │
     ▼
Response: "Based on your love for spicy Thai...
🌶️ Pok Pok - Authentic Northern Thai ($$)
🌶️ Pestle Rock - Modern Thai tapas ($$)"

Total LLM Calls: 1
```

### Example 3: "Hello!" (General Chat)
```
User Input: "Hello!"
     │
     ▼
┌─ Router ────────────────────────────────┐
│ No strong keywords                      │
│ LLM Call #1: Classify intent            │
│ → Intent: GENERAL_CHAT                  │
└─────────────────────────────────────────┘
     │
     ▼
┌─ GeneralChatHandler ────────────────────┐
│ LLM Call #2:                            │
│ Generate conversational response        │
└─────────────────────────────────────────┘
     │
     ▼
Response: "Hello! I'm your restaurant 
recommendation assistant..."

Total LLM Calls: 2 (could optimize with 
better keyword matching)
```

## Token Optimization Strategies

| Strategy | Implementation | Savings |
|----------|---------------|---------|
| Quick pattern matching | Regex for "quit", "help" | 100% (no LLM call) |
| Keyword detection | Check for "restaurant", "love", etc. | 100% (no LLM call) |
| Short prompts | Minimal, focused prompt templates | ~50% tokens |
| Low temperature | 0.0 for classification/extraction | Fewer retries |
| Caching | Store static responses | 100% on repeat |

## Data Flow Diagram

```
┌──────────┐     ┌──────────┐     ┌──────────┐
│  User    │────▶│  Agent   │────▶│  Gemini  │
│  Input   │     │  Core    │     │   API    │
└──────────┘     └──────────┘     └──────────┘
                      │                 │
                      │                 │
                      ▼                 ▼
                 ┌──────────┐     ┌──────────┐
                 │  Memory  │     │ Response │
                 │  (JSON)  │     │  Tokens  │
                 └──────────┘     └──────────┘
                      │                 │
                      │                 │
                      ▼                 ▼
                 ┌──────────────────────────┐
                 │    Formatted Response    │
                 │    (Rich Markdown)       │
                 └──────────────────────────┘
                            │
                            ▼
                      ┌──────────┐
                      │  User    │
                      │  Output  │
                      └──────────┘
```

## File Dependencies

```
main.py
├── config.py
└── agent/core.py
    ├── agent/memory.py
    │   └── config.py
    ├── agent/router.py
    │   ├── llm/gemini_client.py
    │   │   └── config.py
    │   └── llm/prompts.py
    ├── tools/preference_extractor.py
    │   ├── tools/base.py
    │   ├── llm/gemini_client.py
    │   └── llm/prompts.py
    ├── tools/restaurant_search.py
    │   ├── tools/base.py
    │   ├── llm/gemini_client.py
    │   └── llm/prompts.py
    └── llm/gemini_client.py
        └── config.py
```
