# PROMPTS_REFERENCE.md - All Prompt Templates

## Overview

This file contains all prompt templates used by the agent. These should be implemented in `llm/prompts.py`.

**Key Principles:**
- Keep prompts SHORT to minimize tokens
- Use clear, structured output formats
- Include examples only when necessary
- Prefer JSON for structured extraction

---

## 1. Intent Classifier

**Purpose:** Quickly classify user intent with minimal tokens.

**File:** `llm/prompts.py` → `INTENT_CLASSIFIER`

```python
INTENT_CLASSIFIER = """Classify the user's intent into ONE category.

Categories:
- GENERAL_CHAT: Greetings, small talk, general questions
- RESTAURANT_SEARCH: Looking for restaurant recommendations
- PREFERENCE_UPDATE: Expressing food preferences, likes, dislikes
- FEEDBACK: Giving feedback about a restaurant or recommendation
- HELP: Asking what you can do

User message: {message}

Respond with ONLY the category name, nothing else."""
```

**Expected Output:** Single word like `GENERAL_CHAT` or `RESTAURANT_SEARCH`

**Token Cost:** ~80 input + ~5 output = ~85 tokens per call

---

## 2. Preference Extractor

**Purpose:** Extract structured food preferences from natural language.

**File:** `llm/prompts.py` → `PREFERENCE_EXTRACTOR`

```python
PREFERENCE_EXTRACTOR = """Extract food preferences from this message.

Message: "{message}"

Extract any mentioned:
- Cuisines liked or disliked
- Dietary restrictions (vegetarian, vegan, gluten-free, allergies)
- Price preferences (budget, moderate, upscale)
- Location preferences
- Atmosphere preferences (casual, romantic, family-friendly)
- Spice tolerance

Respond in this exact JSON format (use null for not mentioned):
{{
    "cuisines_liked": [],
    "cuisines_disliked": [],
    "dietary_restrictions": [],
    "price_preference": null,
    "location": null,
    "atmosphere": [],
    "spice_tolerance": null
}}

Only include preferences explicitly or strongly implied. Be conservative."""
```

**Expected Output:** Valid JSON object

**Token Cost:** ~150 input + ~100 output = ~250 tokens per call

**Parsing Notes:**
- Response may be wrapped in markdown code blocks
- Use regex to extract JSON: `r'\{[^{}]*\}'`
- Filter out null/empty values after parsing

---

## 3. Restaurant Search

**Purpose:** Generate personalized restaurant recommendations.

**File:** `llm/prompts.py` → `RESTAURANT_SEARCH`

```python
RESTAURANT_SEARCH = """You are a knowledgeable restaurant recommendation assistant.

User's preferences from memory:
{preferences}

Previous restaurants recommended (avoid repeating):
{history}

User's current request: {query}

Provide 3-5 restaurant recommendations that match the request and preferences.
For each restaurant include:
- Name and brief description
- Cuisine type
- Price range ($, $$, $$$, $$$$)
- Why it matches their preferences

If you don't know real restaurants for their location, suggest popular/well-known 
restaurant types and chains that would match, or ask for their city.

Be conversational and helpful. Use emoji sparingly for visual appeal."""
```

**Variables:**
- `{preferences}`: Output of `memory.get_preferences_summary()`
- `{history}`: Output of `memory.get_history_summary()`
- `{query}`: User's restaurant request

**Expected Output:** Formatted markdown with restaurant list

**Token Cost:** ~200 input + ~400 output = ~600 tokens per call

---

## 4. General Chat

**Purpose:** Handle general conversation with context awareness.

**File:** `llm/prompts.py` → `GENERAL_CHAT`

```python
GENERAL_CHAT = """You are a friendly restaurant recommendation assistant.
You help people find great places to eat and remember their preferences.

User's known preferences:
{preferences}

Current conversation:
{context}

User: {message}

Respond naturally and helpfully. If the topic relates to food or restaurants,
gently guide toward your specialty. Keep responses concise (2-4 sentences for simple chat).
Be warm and personable."""
```

**Variables:**
- `{preferences}`: User preference summary
- `{context}`: Last 5 conversation turns
- `{message}`: Current user message

**Expected Output:** Natural conversational response

**Token Cost:** ~150-300 input + ~100-200 output = ~250-500 tokens per call

---

## 5. Help Message (Static)

**Purpose:** Show available commands and capabilities.

**File:** `llm/prompts.py` → `HELP_MESSAGE`

```python
HELP_MESSAGE = """
🍽️ **What I Can Do:**

**Find Restaurants**
- "Find me Italian restaurants nearby"
- "I want something spicy for dinner"
- "Recommend a place for a date night"

**Remember Your Preferences**
- Tell me what cuisines you like/dislike
- Share dietary restrictions
- Let me know your budget preference

**Learn From Feedback**
- "I loved that recommendation!"
- "That place was too expensive"

**General Chat**
- I can also have regular conversations!

Just type naturally - I'll figure out what you need! 😊
"""
```

**Note:** This is a static string, NO LLM call required.

---

## Token Budget Estimation

Assuming ~1500 free requests/day with gemini-2.0-flash-exp:

| Action | Avg Tokens | Estimated Cost |
|--------|------------|----------------|
| Intent classification | 85 | Low |
| Preference extraction | 250 | Medium |
| Restaurant search | 600 | Higher |
| General chat | 400 | Medium |
| Help | 0 | Free (static) |

**Optimization Tips:**
1. Skip intent classification when keywords are clear
2. Cache help message (static)
3. Batch preference updates (don't extract on every message)
4. Keep context window small (last 5 turns)

---

## Prompt Testing

Test each prompt independently:

```python
from llm.gemini_client import get_client
from llm.prompts import INTENT_CLASSIFIER

client = get_client()

# Test intent classifier
result = client.generate(
    INTENT_CLASSIFIER.format(message="I love pizza"),
    temperature=0.0
)
print(result)  # Should print: PREFERENCE_UPDATE
```

---

## Common Issues

| Issue | Solution |
|-------|----------|
| JSON parsing fails | Use regex to extract, handle markdown blocks |
| Classification wrong | Add more keywords to router.py |
| Response too long | Reduce max_tokens, add "be concise" |
| Response too short | Remove "be concise", increase max_tokens |
| Rate limits | Add delays, reduce unnecessary calls |
