"""Base classes for LLM-powered tools."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class ToolResult:
    """Result from a tool execution."""

    success: bool
    data: Any
    message: str
    error: Optional[str] = None

    @classmethod
    def ok(cls, data: Any, message: str = "") -> ToolResult:
        """Create a successful result."""
        return cls(success=True, data=data, message=message)

    @classmethod
    def fail(cls, error: str, message: str = "") -> ToolResult:
        """Create a failed result."""
        return cls(success=False, data=None, message=message, error=error)


class BaseTool(ABC):
    """Abstract base class for LLM-powered tools."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Tool name for identification."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Brief description of what the tool does."""
        pass

    @abstractmethod
    def execute(self, user_input: str, **kwargs: Any) -> ToolResult:
        """
        Execute the tool.

        Args:
            user_input: The user's input that triggered this tool.
            **kwargs: Additional context-specific arguments.

        Returns:
            ToolResult with execution outcome.
        """
        pass
