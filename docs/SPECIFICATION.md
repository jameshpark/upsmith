# SPECIFICATION.md - Restaurant Agent Full Specification

## 1. Executive Summary

Build a CLI-based intelligent chat agent that:
- Conducts natural conversations using Google Gemini
- Remembers user preferences across sessions
- Provides personalized restaurant recommendations
- Uses LLM-powered tools for intelligent task execution
- Minimizes API costs through smart architecture

---

## 2. Functional Requirements

### 2.1 General Conversation
- Respond naturally to greetings, small talk, general questions
- Answer general knowledge questions (leverage Gemini's training)
- Maintain conversational context within a session
- Be helpful, concise, and friendly

### 2.2 Restaurant Recommendations (Specialized Workflow)

**Capabilities:**
- Search for restaurants by cuisine, location, price range
- Remember user's dietary restrictions, favorite cuisines, budget preferences
- Provide personalized recommendations based on history
- Suggest new restaurants user hasn't tried
- Remember past recommendations and user feedback

**Example Interactions:**
```
User: I'm looking for a good sushi place
Agent: [Checks memory for location preference]
       Based on your preference for the downtown area, here are some sushi recommendations:
       1. Nobu - High-end omakase experience ($$$)
       2. Sushi Roku - Contemporary Japanese ($$)
       3. Kura Revolving Sushi - Fun conveyor belt style ($)
       
       Would you like more details on any of these?

User: I loved Sushi Roku!
Agent: [Stores positive feedback in memory]
       Great! I've noted that you enjoyed Sushi Roku. I'll keep that in mind 
       for future recommendations. Would you like similar restaurants?
```

### 2.3 Preference Learning
- Extract preferences implicitly from conversation
- Store preferences persistently
- Use preferences to personalize all recommendations
- Allow users to explicitly update preferences

**Preference Categories:**
```python
{
    "cuisines_liked": ["thai", "japanese", "italian"],
    "cuisines_disliked": ["seafood"],
    "dietary_restrictions": ["vegetarian", "gluten-free"],
    "price_preference": "moderate",  # budget, moderate, upscale, any
    "location": "downtown seattle",
    "atmosphere_preference": ["casual", "date-night"],
    "spice_tolerance": "high"
}
```

### 2.4 Memory System

**What to Remember:**
- User preferences (as above)
- Past restaurant recommendations given
- User feedback on recommendations (liked/disliked)
- User's name (if provided)
- Key conversation topics
- Last interaction timestamp

**Memory Schema:**
```json
{
    "version": "1.0",
    "created_at": "2025-01-15T10:00:00",
    "updated_at": "2025-01-15T12:30:00",
    "user_name": null,
    "session_count": 5,
    "preferences": {
        "cuisines_liked": ["japanese", "thai"],
        "cuisines_disliked": [],
        "dietary_restrictions": [],
        "price_preference": null,
        "location": null,
        "atmosphere": [],
        "spice_tolerance": null
    },
    "restaurant_history": [
        {
            "name": "Sushi Roku",
            "cuisine": "japanese",
            "recommended_on": "2025-01-15T10:30:00",
            "user_feedback": "positive",
            "notes": "User said they loved it"
        }
    ],
    "conversation_history": {
        "recent_turns": [
            {
                "timestamp": "2025-01-15T10:30:00",
                "user_message": "Find me sushi",
                "agent_response": "Based on your preferences...",
                "intent": "restaurant_search"
            }
        ],
        "session_summary": "",
        "key_facts": ["Searched for: sushi restaurants"],
        "total_turns": 1
    }
}
```

---

## 3. Technical Requirements

### 3.1 LLM Integration (Google Gemini)

**API Configuration:**
```python
from google import genai

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
# Model: gemini-2.0-flash-exp (free tier)
```

**Free Tier Limits (as of 2024):**
- gemini-2.0-flash-exp: 10 RPM, 4M TPM, 1500 RPD
- gemini-1.5-flash: 15 RPM, 1M TPM, 1500 RPD

**Optimization Strategies:**
1. Use shortest effective prompts
2. Cache common responses (greetings, help text)
3. Batch preference extraction (don't call LLM for every message)
4. Use intent routing to avoid unnecessary tool calls
5. Rate limit handling with exponential backoff

### 3.2 Tool System

**Required Tools (all LLM-powered):**

| Tool | Purpose | LLM Usage |
|------|---------|-----------|
| `preference_extractor` | Extract preferences from user text | Structured extraction prompt |
| `restaurant_search` | Find restaurants matching criteria | Uses Gemini's knowledge + personalization |
| `recommendation_engine` | Personalized suggestions | Combines memory + search results |

**Tool Interface:**
```python
from abc import ABC, abstractmethod
from dataclasses import dataclass

@dataclass
class ToolResult:
    success: bool
    data: dict
    message: str

class BaseTool(ABC):
    name: str
    description: str
    
    @abstractmethod
    async def execute(self, input_data: dict, memory: dict) -> ToolResult:
        pass
```

### 3.3 Coordination / Intelligence Layer

**The "intelligence" comes from:**

1. **Intent Routing** (cheap classification call)
   ```
   User message → Classify intent → Route to appropriate handler
   
   Intents:
   - GENERAL_CHAT: General conversation, greetings
   - RESTAURANT_SEARCH: Looking for restaurants
   - PREFERENCE_UPDATE: Expressing likes/dislikes
   - FEEDBACK: Giving feedback on recommendation
   - HELP: Asking what the agent can do
   ```

2. **Memory-Aware Prompting**
   - Inject relevant memory into prompts
   - Don't repeat recommendations already given
   - Personalize based on known preferences

3. **Multi-Step Reasoning** (for complex queries)
   ```
   "Find me a restaurant for a date night that's not too expensive"
   
   Step 1: Extract constraints (date-night, moderate price)
   Step 2: Check memory for location, cuisine preferences
   Step 3: Search with combined criteria
   Step 4: Filter out previously recommended places
   Step 5: Personalize ranking based on past feedback
   Step 6: Format and present results
   ```

4. **Graceful Degradation**
   - If API fails, use cached responses where possible
   - If no restaurants found, suggest alternatives
   - If preferences unclear, ask clarifying questions

### 3.4 CLI Interface

**Using Rich library for better UX:**
```python
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

console = Console()

# Show agent response
console.print(Panel(response, title="🍽️ Agent", border_style="green"))

# Show thinking/loading
with console.status("[bold green]Thinking..."):
    response = await agent.process(user_input)
```

**Interface Flow:**
```
╭─────────────────────────────────────────────────────────╮
│  🍽️  Restaurant Agent                                   │
│  Type 'help' for commands, 'quit' to exit              │
╰─────────────────────────────────────────────────────────╯

You: Hi there!

╭─ Agent ─────────────────────────────────────────────────╮
│ Hello! I'm your restaurant recommendation assistant.    │
│ I can help you find great places to eat based on your  │
│ preferences. What are you in the mood for today?       │
╰─────────────────────────────────────────────────────────╯

You: I love spicy food

╭─ Agent ─────────────────────────────────────────────────╮
│ Great! I've noted that you enjoy spicy food. 🌶️        │
│ This will help me give you better recommendations.     │
│ Any particular cuisine you're craving?                 │
╰─────────────────────────────────────────────────────────╯
```

---

## 4. Non-Functional Requirements

### 4.1 Performance
- Response time < 5 seconds for simple queries
- Response time < 10 seconds for complex searches
- Memory load/save < 100ms

### 4.2 Reliability
- Graceful handling of API errors
- No crashes on malformed input
- Automatic retry with backoff for rate limits

### 4.3 Usability
- Clear, concise responses
- Helpful error messages
- Easy to understand what the agent can do

---

## 5. Data Persistence

### 5.1 Memory File Format
```json
{
  "version": "1.0",
  "created_at": "2025-01-15T10:00:00",
  "updated_at": "2025-01-15T12:30:00",
  "user_name": null,
  "session_count": 5,
  "preferences": {
    "cuisines_liked": [],
    "cuisines_disliked": [],
    "dietary_restrictions": [],
    "price_preference": null,
    "location": null,
    "atmosphere": [],
    "spice_tolerance": null
  },
  "restaurant_history": [],
  "conversation_history": {
    "recent_turns": [],
    "session_summary": "",
    "key_facts": [],
    "total_turns": 0
  }
}
```

### 5.2 File Location
- Default: `./data/memory.json`
- Create directory if not exists
- Backup before overwrite (optional)

---

## 6. Error Handling

| Error Type | Handling |
|------------|----------|
| API Key Missing | Exit with clear instructions |
| Rate Limit | Wait and retry with backoff |
| Network Error | Retry 3 times, then graceful message |
| Invalid Input | Ask for clarification |
| Memory Corruption | Reset to defaults with warning |

---

## 7. Testing Checklist

### Basic Functionality
- [ ] Agent starts without errors
- [ ] Can have general conversation
- [ ] Responds to greetings appropriately
- [ ] Handles unknown queries gracefully

### Restaurant Features
- [ ] Can search for restaurants by cuisine
- [ ] Can search by location
- [ ] Can search by price range
- [ ] Combines multiple criteria

### Memory
- [ ] Saves preferences to file
- [ ] Loads preferences on startup
- [ ] Remembers past recommendations
- [ ] Preferences affect recommendations

### Edge Cases
- [ ] Empty input handled
- [ ] Very long input handled
- [ ] API errors handled
- [ ] Missing memory file handled

---

## 8. Example Session

```
$ python main.py

╭──────────────────────────────────────────────────────────╮
│  🍽️  Restaurant Recommendation Agent                     │
│  I remember your preferences across sessions!            │
│  Type 'help' for commands, 'quit' to exit               │
╰──────────────────────────────────────────────────────────╯

[Loaded preferences: spicy food lover, prefers Thai and Japanese]

You: Hey! Looking for dinner tonight

╭─ Agent ────────────────────────────────────────────────╮
│ Hi! Based on your love for spicy food, here are some  │
│ dinner suggestions:                                    │
│                                                        │
│ 🌶️ **Thai Recommendations:**                          │
│ • Pok Pok - Authentic Northern Thai ($$)              │
│ • Pestle Rock - Modern Thai tapas ($$)                │
│                                                        │
│ 🍣 **Japanese with Heat:**                            │
│ • Ramen Danbo - Spicy tonkotsu ramen ($)              │
│                                                        │
│ Want more options or details on any of these?         │
╰────────────────────────────────────────────────────────╯

You: Tell me more about Pok Pok

╭─ Agent ────────────────────────────────────────────────╮
│ **Pok Pok** 🌶️🌶️🌶️                                    │
│                                                        │
│ A James Beard award-winning restaurant known for      │
│ authentic Northern Thai street food. Famous for their │
│ fish sauce wings and drinking vinegars.               │
│                                                        │
│ • Price: $$ (entrees $15-25)                          │
│ • Vibe: Casual, bustling                              │
│ • Best for: Adventurous eaters, spice lovers          │
│ • Note: Can get crowded, consider reservations        │
│                                                        │
│ Would you like me to remember this as a place you're  │
│ interested in?                                         │
╰────────────────────────────────────────────────────────╯

You: Yes! I went there and loved it

╭─ Agent ────────────────────────────────────────────────╮
│ Awesome! 🎉 I've saved Pok Pok as a restaurant you    │
│ loved. I'll use this to find similar places you might │
│ enjoy in the future. Anything else I can help with?   │
╰────────────────────────────────────────────────────────╯

You: quit

╭──────────────────────────────────────────────────────────╮
│  Goodbye! Your preferences have been saved.             │
│  See you next time! 🍽️                                  │
╰──────────────────────────────────────────────────────────╯
```

---

## 9. Future Enhancements (Out of Scope)

These are NOT required but noted for potential evolution:
- Integration with real restaurant APIs (Yelp, Google Places)
- Reservation booking
- Multi-user support
- Web interface
- Voice interaction
