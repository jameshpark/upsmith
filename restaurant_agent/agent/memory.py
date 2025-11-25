"""Persistent memory system for the Restaurant Agent."""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Optional

from config import config


@dataclass
class UserPreferences:
    """User's food and restaurant preferences."""

    cuisines_liked: list[str] = field(default_factory=list)
    cuisines_disliked: list[str] = field(default_factory=list)
    dietary_restrictions: list[str] = field(default_factory=list)
    price_preference: Optional[str] = None  # budget, moderate, upscale, fine-dining
    location: Optional[str] = None
    atmosphere: list[str] = field(default_factory=list)
    spice_tolerance: Optional[str] = None  # none, mild, medium, high, very-high

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> UserPreferences:
        """Create from dictionary."""
        return cls(
            cuisines_liked=data.get("cuisines_liked", []),
            cuisines_disliked=data.get("cuisines_disliked", []),
            dietary_restrictions=data.get("dietary_restrictions", []),
            price_preference=data.get("price_preference"),
            location=data.get("location"),
            atmosphere=data.get("atmosphere", []),
            spice_tolerance=data.get("spice_tolerance"),
        )

    def is_empty(self) -> bool:
        """Check if preferences are essentially empty."""
        return (
            not self.cuisines_liked
            and not self.cuisines_disliked
            and not self.dietary_restrictions
            and not self.price_preference
            and not self.location
            and not self.atmosphere
            and not self.spice_tolerance
        )


@dataclass
class RestaurantRecord:
    """Record of a restaurant recommendation."""

    name: str
    cuisine: str
    recommended_on: str  # ISO format datetime string
    user_feedback: Optional[str] = None  # positive, negative, neutral
    notes: Optional[str] = None

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> RestaurantRecord:
        """Create from dictionary."""
        return cls(
            name=data.get("name", "Unknown"),
            cuisine=data.get("cuisine", "Unknown"),
            recommended_on=data.get("recommended_on", datetime.now().isoformat()),
            user_feedback=data.get("user_feedback"),
            notes=data.get("notes"),
        )


@dataclass
class Memory:
    """Complete memory state for the agent."""

    version: str = "1.0"
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    user_name: Optional[str] = None
    preferences: UserPreferences = field(default_factory=UserPreferences)
    restaurant_history: list[RestaurantRecord] = field(default_factory=list)
    session_count: int = 0

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "version": self.version,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "user_name": self.user_name,
            "preferences": self.preferences.to_dict(),
            "restaurant_history": [r.to_dict() for r in self.restaurant_history],
            "session_count": self.session_count,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Memory:
        """Create from dictionary."""
        preferences = UserPreferences.from_dict(data.get("preferences", {}))
        history = [
            RestaurantRecord.from_dict(r)
            for r in data.get("restaurant_history", [])
        ]
        return cls(
            version=data.get("version", "1.0"),
            created_at=data.get("created_at", datetime.now().isoformat()),
            updated_at=data.get("updated_at", datetime.now().isoformat()),
            user_name=data.get("user_name"),
            preferences=preferences,
            restaurant_history=history,
            session_count=data.get("session_count", 0),
        )


class MemoryManager:
    """Manages persistent memory with JSON file storage."""

    def __init__(self, memory_file: Optional[Path] = None) -> None:
        """
        Initialize the memory manager.

        Args:
            memory_file: Path to memory file. Defaults to config.MEMORY_FILE.
        """
        self._memory_file = memory_file or config.MEMORY_FILE
        self._memory: Memory = self._load()

        # Increment session count on initialization
        self._memory.session_count += 1
        self.save()

        if config.DEBUG:
            print(f"[DEBUG] MemoryManager loaded. Session #{self._memory.session_count}")

    def _load(self) -> Memory:
        """Load memory from file or create new."""
        config.ensure_data_dir()

        if self._memory_file.exists():
            try:
                with open(self._memory_file, "r") as f:
                    data = json.load(f)
                if config.DEBUG:
                    print(f"[DEBUG] Loaded memory from {self._memory_file}")
                return Memory.from_dict(data)
            except (json.JSONDecodeError, KeyError) as e:
                if config.DEBUG:
                    print(f"[DEBUG] Error loading memory, creating new: {e}")
                return Memory()
        else:
            if config.DEBUG:
                print(f"[DEBUG] No memory file found, creating new")
            return Memory()

    def save(self) -> None:
        """Save memory to file."""
        self._memory.updated_at = datetime.now().isoformat()
        config.ensure_data_dir()

        with open(self._memory_file, "w") as f:
            json.dump(self._memory.to_dict(), f, indent=2)

        if config.DEBUG:
            print(f"[DEBUG] Saved memory to {self._memory_file}")

    @property
    def memory(self) -> Memory:
        """Access the current memory state."""
        return self._memory

    @property
    def preferences(self) -> UserPreferences:
        """Shortcut to access preferences."""
        return self._memory.preferences

    @property
    def session_count(self) -> int:
        """Get current session count."""
        return self._memory.session_count

    def update_preferences(self, updates: dict) -> None:
        """
        Update user preferences with new values.

        Args:
            updates: Dictionary of preference updates.
        """
        prefs = self._memory.preferences

        # Merge list fields (append unique values)
        list_fields = ["cuisines_liked", "cuisines_disliked", "dietary_restrictions", "atmosphere"]
        for field in list_fields:
            if field in updates and updates[field]:
                current = getattr(prefs, field)
                new_values = updates[field]
                # Add only unique values
                for val in new_values:
                    if val.lower() not in [v.lower() for v in current]:
                        current.append(val)

        # Update scalar fields (overwrite)
        scalar_fields = ["price_preference", "location", "spice_tolerance"]
        for field in scalar_fields:
            if field in updates and updates[field]:
                setattr(prefs, field, updates[field])

        self.save()

        if config.DEBUG:
            print(f"[DEBUG] Updated preferences: {updates}")

    def add_restaurant(
        self,
        name: str,
        cuisine: str,
        feedback: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> None:
        """
        Add a restaurant to history.

        Args:
            name: Restaurant name.
            cuisine: Cuisine type.
            feedback: User feedback (positive/negative/neutral).
            notes: Additional notes.
        """
        record = RestaurantRecord(
            name=name,
            cuisine=cuisine,
            recommended_on=datetime.now().isoformat(),
            user_feedback=feedback,
            notes=notes,
        )
        self._memory.restaurant_history.append(record)
        self.save()

        if config.DEBUG:
            print(f"[DEBUG] Added restaurant: {name}")

    def update_restaurant_feedback(
        self,
        restaurant_name: str,
        feedback: str,
        notes: Optional[str] = None,
    ) -> bool:
        """
        Update feedback for a previously recommended restaurant.

        Args:
            restaurant_name: Name of the restaurant.
            feedback: User feedback (positive/negative/neutral).
            notes: Additional notes.

        Returns:
            True if restaurant was found and updated, False otherwise.
        """
        for record in reversed(self._memory.restaurant_history):
            if record.name.lower() == restaurant_name.lower():
                record.user_feedback = feedback
                if notes:
                    record.notes = notes
                self.save()
                return True
        return False

    def get_preferences_summary(self) -> str:
        """
        Get a human-readable summary of user preferences.

        Returns:
            Summary string of preferences.
        """
        prefs = self._memory.preferences

        if prefs.is_empty():
            return "No preferences recorded yet."

        parts = []

        if prefs.cuisines_liked:
            parts.append(f"Enjoys: {', '.join(prefs.cuisines_liked)}")

        if prefs.cuisines_disliked:
            parts.append(f"Avoids: {', '.join(prefs.cuisines_disliked)}")

        if prefs.dietary_restrictions:
            parts.append(f"Dietary: {', '.join(prefs.dietary_restrictions)}")

        if prefs.price_preference:
            parts.append(f"Price range: {prefs.price_preference}")

        if prefs.location:
            parts.append(f"Area: {prefs.location}")

        if prefs.atmosphere:
            parts.append(f"Atmosphere: {', '.join(prefs.atmosphere)}")

        if prefs.spice_tolerance:
            parts.append(f"Spice tolerance: {prefs.spice_tolerance}")

        return "\n".join(parts) if parts else "No preferences recorded yet."

    def get_history_summary(self) -> str:
        """
        Get a summary of restaurant history.

        Returns:
            Summary string of past recommendations.
        """
        if not self._memory.restaurant_history:
            return "No previous recommendations."

        # Get last 5 restaurants
        recent = self._memory.restaurant_history[-5:]
        lines = []
        for r in recent:
            feedback_icon = {"positive": "+", "negative": "-", "neutral": "~"}.get(
                r.user_feedback or "", "?"
            )
            lines.append(f"[{feedback_icon}] {r.name} ({r.cuisine})")

        return "\n".join(lines)

    def set_user_name(self, name: str) -> None:
        """Set the user's name."""
        self._memory.user_name = name
        self.save()

    def is_returning_user(self) -> bool:
        """Check if this is a returning user."""
        return self._memory.session_count > 1

    def get_visited_restaurants(self) -> list[RestaurantRecord]:
        """
        Get restaurants the user has actually visited (provided feedback on).

        Returns:
            List of RestaurantRecords with user_feedback set.
        """
        return [
            r for r in self._memory.restaurant_history
            if r.user_feedback is not None
        ]

    def get_recommended_restaurants(self) -> list[RestaurantRecord]:
        """
        Get all restaurants that have been recommended to the user.

        Returns:
            List of all RestaurantRecords.
        """
        return self._memory.restaurant_history.copy()

    def get_visited_restaurants_summary(self) -> str:
        """
        Get a human-readable summary of restaurants the user has visited.

        Returns:
            Summary string of visited restaurants with feedback.
        """
        visited = self.get_visited_restaurants()

        if not visited:
            return "You haven't provided feedback on any restaurants yet."

        lines = []
        for r in visited:
            feedback_text = {
                "positive": "loved it",
                "negative": "didn't enjoy it",
                "neutral": "had a neutral experience"
            }.get(r.user_feedback or "", "visited")

            line = f"- {r.name} ({r.cuisine}) - {feedback_text}"
            if r.notes:
                line += f": {r.notes}"
            lines.append(line)

        return "\n".join(lines)

    def get_recommended_restaurants_summary(self) -> str:
        """
        Get a human-readable summary of all recommended restaurants.

        Returns:
            Summary string of recommended restaurants.
        """
        recommended = self.get_recommended_restaurants()

        if not recommended:
            return "I haven't recommended any restaurants to you yet."

        lines = []
        for r in recommended:
            visited_marker = "✓" if r.user_feedback else ""
            line = f"- {r.name} ({r.cuisine}) {visited_marker}"
            lines.append(line)

        return "\n".join(lines)

    def find_restaurant_by_name(self, name: str) -> RestaurantRecord | None:
        """
        Find a restaurant record by name (case-insensitive).

        Args:
            name: Restaurant name to search for.

        Returns:
            RestaurantRecord if found, None otherwise.
        """
        name_lower = name.lower()
        for record in reversed(self._memory.restaurant_history):
            if record.name.lower() == name_lower:
                return record
        return None
