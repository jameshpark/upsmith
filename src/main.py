#!/usr/bin/env python3
"""
Restaurant Agent CLI - Interactive restaurant recommendation assistant.

A personalized dining assistant that remembers your preferences
and provides tailored restaurant recommendations.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

from config import config
from agent.core import RestaurantAgent
from agent.router import Intent


# Initialize Rich console
console = Console()


def print_banner() -> None:
    """Print the welcome banner."""
    banner = """
═════════════════════════════════════════════════
     🍽️  RESTAURANT BOT  🍽️                      
     Your Personal Dining Assistant              
                                                 
     Type 'help' for commands, 'quit' to exit    
═════════════════════════════════════════════════
    """
    console.print(banner, style="bold blue")


def print_response(response: str) -> None:
    """Print agent response with formatting."""
    # Try to render as markdown for rich formatting
    try:
        md = Markdown(response)
        console.print(Panel(md, title="[bold green]RestaurantBot[/]", border_style="green"))
    except Exception:
        console.print(Panel(response, title="[bold green]RestaurantBot[/]", border_style="green"))


def get_user_input() -> str:
    """Get input from user with styled prompt."""
    try:
        console.print()
        user_input = console.input("[bold cyan]You:[/] ")
        return user_input.strip()
    except EOFError:
        return "quit"
    except KeyboardInterrupt:
        console.print()
        return "quit"


def main() -> None:
    """Main entry point for the restaurant agent CLI."""
    if not config.validate():
        console.print(
            "[bold red]Error:[/] GEMINI_API_KEY environment variable is not set.\n"
            "Please set it in your environment or create a .env file with:\n"
            "GEMINI_API_KEY=your_api_key_here",
            style="red",
        )
        sys.exit(1)

    print_banner()

    console.print("[dim]Initializing...[/]")
    try:
        agent = RestaurantAgent()
    except Exception as e:
        console.print(f"[bold red]Error initializing agent:[/] {e}", style="red")
        if config.DEBUG:
            import traceback
            traceback.print_exc()
        sys.exit(1)

    print_response(agent.get_welcome_message())

    # Main interaction loop
    while True:
        user_input = get_user_input()

        if not user_input:
            continue

        # Process with dynamic status indicator showing progress
        try:
            with console.status(
                "[dim]Processing...[/]",
                spinner="dots",
                spinner_style="dim",
            ) as status:
                # Create callback to update status display
                def update_status(msg: str) -> None:
                    status.update(f"[dim]{msg}[/]")

                response, intent = agent.process(user_input, status_callback=update_status)

        except Exception as e:
            console.print(f"[bold red]Error:[/] {e}", style="red")
            if config.DEBUG:
                import traceback
                traceback.print_exc()
            continue

        print_response(response)

        if intent == Intent.QUIT:
            console.print("\n[bold blue]Goodbye! Enjoy your meal! 🍽️[/]\n")
            break


if __name__ == "__main__":
    main()
