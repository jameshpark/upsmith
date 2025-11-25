# IMPLEMENTATION_GUIDE.md - Step-by-Step Build Guide

## Build Order

Execute these steps IN ORDER. Each step builds on the previous.

---

## Step 1: Project Setup

### 1.1 Create Directory Structure
```bash
mkdir -p src/{agent,tools,llm,data}
touch src/__init__.py
touch src/agent/__init__.py
touch src/tools/__init__.py
touch src/llm/__init__.py
```

### 1.2 Create pyproject.toml (Poetry)
```toml
[tool.poetry]
name = "restaurant-agent"
version = "1.0.0"
description = "A personalized restaurant recommendation chat agent powered by Google Gemini"
package-mode = false

[tool.poetry.dependencies]
python = "^3.12.12"
google-genai = "^1.0.0"
rich = "^13.0.0"
python-dotenv = "^1.0.0"

[build-system]
requires = ["poetry-core"]
build-backend = "poetry.core.masonry.api"
```

### 1.3 Install Dependencies
```bash
# From project root
make build

# Or manually
cd src && poetry install
```

---

## Step 2: Configuration (config.py)

```python
"""Configuration management for the restaurant agent."""
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Gemini API
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    GEMINI_MODEL = "gemini-2.0-flash-exp"  # Free tier, fastest
    GEMINI_MODEL_FALLBACK = "gemini-1.5-flash"
    
    # Paths
    MEMORY_FILE = os.getenv("MEMORY_FILE", "data/memory.json")
    
    # Agent settings
    MAX_RETRIES = 3
    RETRY_DELAY = 1.0  # seconds
    
    # Debug
    DEBUG = os.getenv("DEBUG", "0") == "1"
    
    @classmethod
    def validate(cls):
        """Validate required configuration."""
        if not cls.GEMINI_API_KEY:
            raise ValueError(
                "GEMINI_API_KEY environment variable is required.\n"
                "Get your free API key at: https://makersuite.google.com/app/apikey"
            )
```

---

## Step 3: Gemini Client (llm/gemini_client.py)

```python
"""Gemini API client with retry logic and error handling."""
import time
from typing import Optional
from google import genai
from google.genai import types
from config import config

class GeminiClient:
    """Wrapper for Google Gemini API with retry logic."""

    def __init__(self):
        self._client = genai.Client(api_key=config.GEMINI_API_KEY)
        self._model = config.GEMINI_MODEL
        self._request_count = 0

    def generate(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        temperature: float = 0.7,
        max_output_tokens: int = 1024
    ) -> str:
        """
        Generate a response from Gemini.

        Args:
            prompt: The user prompt
            system_instruction: Optional system context
            temperature: Creativity (0.0-1.0)
            max_output_tokens: Maximum response length

        Returns:
            Generated text response
        """
        for attempt in range(config.MAX_RETRIES):
            try:
                response = self._client.models.generate_content(
                    model=self._model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        temperature=temperature,
                        max_output_tokens=max_output_tokens,
                    )
                )

                self._request_count += 1

                if response.text:
                    return response.text.strip()
                else:
                    return "I apologize, I couldn't generate a response."

            except Exception as e:
                if "429" in str(e) or "quota" in str(e).lower():
                    # Rate limit - wait and retry
                    wait_time = config.RETRY_DELAY * (2 ** attempt)
                    if config.DEBUG:
                        print(f"Rate limited, waiting {wait_time}s...")
                    time.sleep(wait_time)
                elif attempt == config.MAX_RETRIES - 1:
                    raise
                else:
                    time.sleep(config.RETRY_DELAY)

        return "I'm having trouble connecting. Please try again."

    @property
    def request_count(self) -> int:
        """Track number of API requests made."""
        return self._request_count


# Singleton instance
_client: Optional[GeminiClient] = None

def get_client() -> GeminiClient:
    """Get or create the Gemini client singleton."""
    global _client
    if _client is None:
        _client = GeminiClient()
    return _client
```

---

## Step 4: Prompt Templates (llm/prompts.py)

```python
"""All prompt templates for the agent."""

# Intent classification prompt (keep short for efficiency)
INTENT_CLASSIFIER = """Classify the user's intent into ONE category.

Categories:
- GENERAL_CHAT: Greetings, small talk, general questions
- RESTAURANT_SEARCH: Looking for restaurant recommendations
- PREFERENCE_UPDATE: Expressing food preferences, likes, dislikes
- FEEDBACK: Giving feedback about a restaurant or recommendation
- HELP: Asking what you can do

User message: {message}

Respond with ONLY the category name, nothing else."""


# Preference extraction prompt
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


# Restaurant search prompt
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


# General conversation prompt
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


# Help message (static, no LLM needed)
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

---

## Step 5: Memory System (agent/memory.py)

```python
"""Persistent memory system for the agent."""
import json
import os
from datetime import datetime
from typing import Optional, Dict, List, Any
from dataclasses import dataclass, field, asdict
from config import Config


@dataclass
class UserPreferences:
    """User's food preferences."""
    cuisines_liked: List[str] = field(default_factory=list)
    cuisines_disliked: List[str] = field(default_factory=list)
    dietary_restrictions: List[str] = field(default_factory=list)
    price_preference: Optional[str] = None  # budget, moderate, upscale, any
    location: Optional[str] = None
    atmosphere: List[str] = field(default_factory=list)
    spice_tolerance: Optional[str] = None  # low, medium, high


@dataclass
class RestaurantRecord:
    """A restaurant that was recommended."""
    name: str
    cuisine: str
    recommended_on: str
    user_feedback: Optional[str] = None  # positive, negative, neutral
    notes: Optional[str] = None


@dataclass
class ConversationTurn:
    """A single exchange between user and agent."""
    timestamp: str
    user_message: str
    agent_response: str
    intent: str


@dataclass
class ConversationHistory:
    """Manages conversation history with efficient storage."""
    recent_turns: List[ConversationTurn] = field(default_factory=list)
    session_summary: str = ""
    key_facts: List[str] = field(default_factory=list)
    total_turns: int = 0


@dataclass
class Memory:
    """Complete memory state."""
    version: str = "1.0"
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    user_name: Optional[str] = None
    preferences: UserPreferences = field(default_factory=UserPreferences)
    restaurant_history: List[RestaurantRecord] = field(default_factory=list)
    conversation_history: ConversationHistory = field(default_factory=ConversationHistory)
    session_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        data = asdict(self)
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Memory":
        """Create Memory from dictionary."""
        prefs_data = data.get("preferences", {})
        preferences = UserPreferences(**prefs_data)

        history = [
            RestaurantRecord(**r) for r in data.get("restaurant_history", [])
        ]

        # Parse conversation history
        conv_data = data.get("conversation_history", {})
        turns = [ConversationTurn(**t) for t in conv_data.get("recent_turns", [])]
        conversation_history = ConversationHistory(
            recent_turns=turns,
            session_summary=conv_data.get("session_summary", ""),
            key_facts=conv_data.get("key_facts", []),
            total_turns=conv_data.get("total_turns", 0)
        )

        return cls(
            version=data.get("version", "1.0"),
            created_at=data.get("created_at", datetime.now().isoformat()),
            updated_at=data.get("updated_at", datetime.now().isoformat()),
            user_name=data.get("user_name"),
            preferences=preferences,
            restaurant_history=history,
            conversation_history=conversation_history,
            session_count=data.get("session_count", 0)
        )


class MemoryManager:
    """Manages persistent memory storage."""
    
    def __init__(self, filepath: str = None):
        self.filepath = filepath or Config.MEMORY_FILE
        self.memory = self._load()
    
    def _load(self) -> Memory:
        """Load memory from file or create new."""
        if os.path.exists(self.filepath):
            try:
                with open(self.filepath, "r") as f:
                    data = json.load(f)
                memory = Memory.from_dict(data)
                memory.session_count += 1
                return memory
            except (json.JSONDecodeError, KeyError) as e:
                if Config.DEBUG:
                    print(f"Memory corrupted, resetting: {e}")
                return Memory()
        return Memory()
    
    def save(self) -> None:
        """Save memory to file."""
        self.memory.updated_at = datetime.now().isoformat()
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(self.filepath) or ".", exist_ok=True)
        
        with open(self.filepath, "w") as f:
            json.dump(self.memory.to_dict(), f, indent=2)
    
    def update_preferences(self, new_prefs: Dict[str, Any]) -> None:
        """Merge new preferences into existing."""
        current = self.memory.preferences
        
        for key, value in new_prefs.items():
            if value is None:
                continue
            if isinstance(value, list):
                # Merge lists, avoid duplicates
                existing = getattr(current, key, [])
                merged = list(set(existing + value))
                setattr(current, key, merged)
            else:
                setattr(current, key, value)
        
        self.save()
    
    def add_restaurant(self, name: str, cuisine: str, feedback: str = None) -> None:
        """Add a restaurant to history."""
        record = RestaurantRecord(
            name=name,
            cuisine=cuisine,
            recommended_on=datetime.now().isoformat(),
            user_feedback=feedback
        )
        self.memory.restaurant_history.append(record)
        self.save()
    
    def get_preferences_summary(self) -> str:
        """Get human-readable preferences summary."""
        p = self.memory.preferences
        parts = []
        
        if p.cuisines_liked:
            parts.append(f"Likes: {', '.join(p.cuisines_liked)}")
        if p.cuisines_disliked:
            parts.append(f"Dislikes: {', '.join(p.cuisines_disliked)}")
        if p.dietary_restrictions:
            parts.append(f"Dietary: {', '.join(p.dietary_restrictions)}")
        if p.price_preference:
            parts.append(f"Price: {p.price_preference}")
        if p.location:
            parts.append(f"Location: {p.location}")
        if p.spice_tolerance:
            parts.append(f"Spice: {p.spice_tolerance}")
            
        return "; ".join(parts) if parts else "No preferences recorded yet"
    
    def get_history_summary(self) -> str:
        """Get list of previously recommended restaurants."""
        if not self.memory.restaurant_history:
            return "No previous recommendations"
        
        recent = self.memory.restaurant_history[-10:]  # Last 10
        return ", ".join(r.name for r in recent)
```

---

## Step 6: Intent Router (agent/router.py)

```python
"""Intent classification for routing user messages."""
import re
from enum import Enum
from typing import Tuple
from llm.gemini_client import get_client
from llm.prompts import INTENT_CLASSIFIER


class Intent(Enum):
    """Possible user intents."""
    GENERAL_CHAT = "general_chat"
    RESTAURANT_SEARCH = "restaurant_search"
    PREFERENCE_UPDATE = "preference_update"
    FEEDBACK = "feedback"
    HELP = "help"
    QUIT = "quit"


class IntentRouter:
    """Classifies user messages into intents."""
    
    # Keywords for quick classification (avoid LLM call)
    QUICK_PATTERNS = {
        Intent.QUIT: r"\b(quit|exit|bye|goodbye)\b",
        Intent.HELP: r"\b(help|what can you do|commands)\b",
    }
    
    # Keywords that strongly suggest restaurant intent
    RESTAURANT_KEYWORDS = [
        "restaurant", "eat", "food", "hungry", "dinner", "lunch", 
        "breakfast", "recommend", "suggestion", "place to eat",
        "cuisine", "sushi", "pizza", "thai", "italian", "mexican",
        "chinese", "indian", "burger", "steak", "seafood"
    ]
    
    # Keywords suggesting preference update
    PREFERENCE_KEYWORDS = [
        "i like", "i love", "i hate", "i prefer", "i'm allergic",
        "i don't eat", "i can't eat", "vegetarian", "vegan",
        "my favorite", "i enjoy"
    ]
    
    def __init__(self):
        self.client = get_client()
    
    def classify(self, message: str) -> Tuple[Intent, float]:
        """
        Classify user message intent.
        
        Returns:
            Tuple of (Intent, confidence 0.0-1.0)
        """
        message_lower = message.lower().strip()
        
        # Quick pattern matching first (no LLM call)
        for intent, pattern in self.QUICK_PATTERNS.items():
            if re.search(pattern, message_lower, re.IGNORECASE):
                return intent, 1.0
        
        # Check for strong restaurant signals
        if any(kw in message_lower for kw in self.RESTAURANT_KEYWORDS):
            return Intent.RESTAURANT_SEARCH, 0.9
        
        # Check for preference signals
        if any(kw in message_lower for kw in self.PREFERENCE_KEYWORDS):
            return Intent.PREFERENCE_UPDATE, 0.9
        
        # For ambiguous cases, use LLM classification
        try:
            response = self.client.generate(
                INTENT_CLASSIFIER.format(message=message),
                temperature=0.0,  # Deterministic
                max_tokens=20
            )
            
            # Parse response
            response_upper = response.upper().strip()
            
            if "RESTAURANT" in response_upper:
                return Intent.RESTAURANT_SEARCH, 0.8
            elif "PREFERENCE" in response_upper:
                return Intent.PREFERENCE_UPDATE, 0.8
            elif "FEEDBACK" in response_upper:
                return Intent.FEEDBACK, 0.8
            elif "HELP" in response_upper:
                return Intent.HELP, 0.8
            else:
                return Intent.GENERAL_CHAT, 0.7
                
        except Exception:
            # Default to general chat on error
            return Intent.GENERAL_CHAT, 0.5
```

---

## Step 7: Tools (tools/base.py, tools/preference_extractor.py, tools/restaurant_search.py)

### tools/base.py
```python
"""Base class for all tools."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict


@dataclass
class ToolResult:
    """Result from a tool execution."""
    success: bool
    data: Dict[str, Any]
    message: str


class BaseTool(ABC):
    """Abstract base class for tools."""
    
    name: str
    description: str
    
    @abstractmethod
    def execute(self, input_data: Dict[str, Any], memory: Dict[str, Any]) -> ToolResult:
        """Execute the tool with given input and memory context."""
        pass
```

### tools/preference_extractor.py
```python
"""LLM-powered preference extraction tool."""
import json
import re
from typing import Dict, Any
from tools.base import BaseTool, ToolResult
from llm.gemini_client import get_client
from llm.prompts import PREFERENCE_EXTRACTOR


class PreferenceExtractorTool(BaseTool):
    """Extracts food preferences from user messages using LLM."""
    
    name = "preference_extractor"
    description = "Extracts food preferences from natural language"
    
    def __init__(self):
        self.client = get_client()
    
    def execute(self, input_data: Dict[str, Any], memory: Dict[str, Any]) -> ToolResult:
        """
        Extract preferences from a message.
        
        Args:
            input_data: {"message": "user message text"}
            memory: Current memory state (unused here)
            
        Returns:
            ToolResult with extracted preferences
        """
        message = input_data.get("message", "")
        
        if not message:
            return ToolResult(
                success=False,
                data={},
                message="No message provided"
            )
        
        try:
            response = self.client.generate(
                PREFERENCE_EXTRACTOR.format(message=message),
                temperature=0.0,  # Deterministic for extraction
                max_tokens=300
            )
            
            # Parse JSON from response
            # Handle potential markdown code blocks
            json_match = re.search(r'\{[^{}]*\}', response, re.DOTALL)
            if json_match:
                preferences = json.loads(json_match.group())
            else:
                preferences = json.loads(response)
            
            # Filter out null/empty values
            filtered = {
                k: v for k, v in preferences.items() 
                if v is not None and v != [] and v != ""
            }
            
            return ToolResult(
                success=True,
                data=filtered,
                message="Preferences extracted successfully"
            )
            
        except (json.JSONDecodeError, Exception) as e:
            return ToolResult(
                success=False,
                data={},
                message=f"Failed to extract preferences: {str(e)}"
            )
```

### tools/restaurant_search.py
```python
"""LLM-powered restaurant search and recommendation tool."""
from typing import Dict, Any
from tools.base import BaseTool, ToolResult
from llm.gemini_client import get_client
from llm.prompts import RESTAURANT_SEARCH


class RestaurantSearchTool(BaseTool):
    """Finds and recommends restaurants using LLM knowledge."""
    
    name = "restaurant_search"
    description = "Search for restaurant recommendations"
    
    def __init__(self):
        self.client = get_client()
    
    def execute(self, input_data: Dict[str, Any], memory: Dict[str, Any]) -> ToolResult:
        """
        Search for restaurants matching criteria.
        
        Args:
            input_data: {"query": "user's restaurant request"}
            memory: {"preferences": "...", "history": "..."}
            
        Returns:
            ToolResult with restaurant recommendations
        """
        query = input_data.get("query", "")
        preferences = memory.get("preferences", "No preferences known")
        history = memory.get("history", "No previous recommendations")
        
        try:
            response = self.client.generate(
                RESTAURANT_SEARCH.format(
                    preferences=preferences,
                    history=history,
                    query=query
                ),
                temperature=0.7,  # Some creativity for recommendations
                max_tokens=800
            )
            
            return ToolResult(
                success=True,
                data={"recommendations": response},
                message="Found restaurant recommendations"
            )
            
        except Exception as e:
            return ToolResult(
                success=False,
                data={},
                message=f"Search failed: {str(e)}"
            )
```

---

## Step 8: Core Agent (agent/core.py)

```python
"""Main agent orchestration."""
from typing import Optional
from agent.memory import MemoryManager
from agent.router import IntentRouter, Intent
from tools.preference_extractor import PreferenceExtractorTool
from tools.restaurant_search import RestaurantSearchTool
from llm.gemini_client import get_client
from llm.prompts import GENERAL_CHAT, HELP_MESSAGE
from config import Config


class RestaurantAgent:
    """Main agent that orchestrates conversation and tools."""
    
    def __init__(self):
        self.memory = MemoryManager()
        self.router = IntentRouter()
        self.client = get_client()
        
        # Initialize tools
        self.preference_tool = PreferenceExtractorTool()
        self.search_tool = RestaurantSearchTool()
        
        # Conversation context (within session)
        self.context: list = []
    
    def process(self, user_input: str) -> tuple[str, bool]:
        """
        Process user input and return response.
        
        Returns:
            Tuple of (response_text, should_continue)
        """
        # Classify intent
        intent, confidence = self.router.classify(user_input)
        
        if Config.DEBUG:
            print(f"[DEBUG] Intent: {intent.value} (confidence: {confidence})")
        
        # Route to appropriate handler
        if intent == Intent.QUIT:
            self.memory.save()
            return "Goodbye! Your preferences have been saved. 🍽️", False
        
        elif intent == Intent.HELP:
            return HELP_MESSAGE, True
        
        elif intent == Intent.PREFERENCE_UPDATE:
            return self._handle_preference_update(user_input), True
        
        elif intent == Intent.RESTAURANT_SEARCH:
            return self._handle_restaurant_search(user_input), True
        
        elif intent == Intent.FEEDBACK:
            return self._handle_feedback(user_input), True
        
        else:  # GENERAL_CHAT
            return self._handle_general_chat(user_input), True
    
    def _handle_preference_update(self, message: str) -> str:
        """Extract and save preferences from message."""
        result = self.preference_tool.execute(
            {"message": message},
            {}
        )
        
        if result.success and result.data:
            self.memory.update_preferences(result.data)
            
            # Acknowledge what we learned
            prefs = result.data
            acknowledgments = []
            
            if prefs.get("cuisines_liked"):
                acknowledgments.append(f"you enjoy {', '.join(prefs['cuisines_liked'])}")
            if prefs.get("dietary_restrictions"):
                acknowledgments.append(f"you're {', '.join(prefs['dietary_restrictions'])}")
            if prefs.get("spice_tolerance"):
                acknowledgments.append(f"you like {prefs['spice_tolerance']} spice levels")
            
            if acknowledgments:
                return f"Got it! I've noted that {' and '.join(acknowledgments)}. This will help me give better recommendations! 😊"
        
        # If no clear preferences, also try to have a conversation
        return self._handle_general_chat(message)
    
    def _handle_restaurant_search(self, query: str) -> str:
        """Search for restaurants based on query and preferences."""
        memory_context = {
            "preferences": self.memory.get_preferences_summary(),
            "history": self.memory.get_history_summary()
        }
        
        result = self.search_tool.execute(
            {"query": query},
            memory_context
        )
        
        if result.success:
            return result.data.get("recommendations", "I couldn't find any matches.")
        else:
            return "I'm having trouble searching right now. Could you try again?"
    
    def _handle_feedback(self, message: str) -> str:
        """Handle user feedback about restaurants."""
        # Simple positive/negative detection
        positive_words = ["love", "great", "amazing", "excellent", "good", "awesome", "loved"]
        negative_words = ["bad", "terrible", "awful", "hate", "disappointing", "worst"]
        
        message_lower = message.lower()
        
        if any(word in message_lower for word in positive_words):
            return "I'm so glad you enjoyed it! 🎉 I'll remember that for future recommendations."
        elif any(word in message_lower for word in negative_words):
            return "I'm sorry to hear that! Thanks for letting me know - I'll keep that in mind."
        else:
            return "Thanks for the feedback! Let me know if you'd like different recommendations."
    
    def _handle_general_chat(self, message: str) -> str:
        """Handle general conversation."""
        # Add to context
        self.context.append(f"User: {message}")
        
        # Keep context manageable
        if len(self.context) > 10:
            self.context = self.context[-10:]
        
        context_str = "\n".join(self.context[-5:])  # Last 5 turns
        
        response = self.client.generate(
            GENERAL_CHAT.format(
                preferences=self.memory.get_preferences_summary(),
                context=context_str,
                message=message
            ),
            temperature=0.8,
            max_tokens=300
        )
        
        # Add response to context
        self.context.append(f"Assistant: {response}")
        
        return response
    
    def get_welcome_message(self) -> str:
        """Get personalized welcome based on memory."""
        if self.memory.memory.session_count > 1:
            prefs = self.memory.get_preferences_summary()
            if prefs != "No preferences recorded yet":
                return f"Welcome back! 🍽️ I remember: {prefs}\n\nWhat are you in the mood for today?"
        
        return "Hello! I'm your restaurant recommendation assistant. Tell me what kind of food you like, and I'll help you find great places to eat! 🍽️"
```

---

## Step 9: Main CLI (main.py)

```python
"""Main entry point - CLI interface."""
import sys
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

from config import Config
from agent.core import RestaurantAgent


def main():
    """Main CLI loop."""
    console = Console()
    
    # Validate config
    try:
        Config.validate()
    except ValueError as e:
        console.print(f"[red]Configuration Error:[/red] {e}")
        sys.exit(1)
    
    # Initialize agent
    try:
        with console.status("[green]Starting agent..."):
            agent = RestaurantAgent()
    except Exception as e:
        console.print(f"[red]Failed to start agent:[/red] {e}")
        sys.exit(1)
    
    # Welcome banner
    console.print(Panel(
        "🍽️  [bold]Restaurant Recommendation Agent[/bold]\n"
        "Type 'help' for commands, 'quit' to exit",
        border_style="green"
    ))
    
    # Show welcome message
    welcome = agent.get_welcome_message()
    console.print(Panel(welcome, title="Agent", border_style="blue"))
    
    # Main loop
    while True:
        try:
            # Get user input
            user_input = console.input("\n[bold cyan]You:[/bold cyan] ").strip()
            
            if not user_input:
                continue
            
            # Process with loading indicator
            with console.status("[green]Thinking..."):
                response, should_continue = agent.process(user_input)
            
            # Display response
            console.print(Panel(
                Markdown(response),
                title="🍽️ Agent",
                border_style="green"
            ))
            
            if not should_continue:
                break
                
        except KeyboardInterrupt:
            console.print("\n[yellow]Interrupted. Saving and exiting...[/yellow]")
            agent.memory.save()
            break
        except Exception as e:
            if Config.DEBUG:
                console.print(f"[red]Error:[/red] {e}")
            else:
                console.print("[red]Something went wrong. Please try again.[/red]")
    
    console.print("[green]Goodbye! 👋[/green]")


if __name__ == "__main__":
    main()
```

---

## Step 10: Final File Checklist

Verify all files exist:

```
src/
├── main.py                      ✓
├── config.py                    ✓
├── pyproject.toml              ✓ (Poetry dependencies)
├── agent/
│   ├── __init__.py             ✓ (empty)
│   ├── core.py                 ✓
│   ├── router.py               ✓
│   └── memory.py               ✓
├── tools/
│   ├── __init__.py             ✓ (empty)
│   ├── base.py                 ✓
│   ├── preference_extractor.py ✓
│   └── restaurant_search.py    ✓
├── llm/
│   ├── __init__.py             ✓ (empty)
│   ├── gemini_client.py        ✓
│   └── prompts.py              ✓
└── data/                        ✓ (directory, memory.json created on run)
```

---

## Step 11: Run and Test

```bash
# Set API key
export GEMINI_API_KEY="your_key_here"

# Install dependencies
make build

# Run the agent
make run

# Or with debug logging
make debug

# Test scenarios:
# 1. "Hi there!" - General chat
# 2. "I love spicy Thai food" - Preference update
# 3. "Find me a restaurant" - Restaurant search
# 4. "help" - Show help
# 5. "quit" - Exit and save
```

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| API key error | Check GEMINI_API_KEY is set |
| Rate limit | Wait 60 seconds, or reduce requests |
| Import errors | Check file structure matches exactly |
| Memory not saving | Check data/ directory exists and is writable |
| JSON parse error | Check prompts.py templates have valid JSON examples |
