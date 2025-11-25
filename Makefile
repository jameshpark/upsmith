# Restaurant Agent Makefile
# Usage: make [target]
# Supports chaining: make clean build run

.PHONY: help build clean run debug test lint format check all

# Default target
.DEFAULT_GOAL := help

# Directory configuration
SRC_DIR := src
PYTHON := poetry run python

# Colors for terminal output
CYAN := \033[36m
GREEN := \033[32m
YELLOW := \033[33m
RED := \033[31m
RESET := \033[0m

#==============================================================================
# HELP
#==============================================================================

help: ## Show this help message
	@echo "$(CYAN)Restaurant Agent - Available Commands$(RESET)"
	@echo ""
	@echo "$(GREEN)Usage:$(RESET) make [target] or make [target1] [target2] ..."
	@echo ""
	@echo "$(YELLOW)Examples:$(RESET)"
	@echo "  make build          - Install dependencies"
	@echo "  make run            - Run the agent"
	@echo "  make clean build    - Clean and rebuild"
	@echo "  make clean build run - Full rebuild and run"
	@echo ""
	@echo "$(CYAN)Targets:$(RESET)"
	@awk 'BEGIN {FS = ":.*##"} /^[a-zA-Z_-]+:.*##/ {printf "  $(GREEN)%-15s$(RESET) %s\n", $$1, $$2}' $(MAKEFILE_LIST)

#==============================================================================
# BUILD
#==============================================================================

build: ## Install dependencies via Poetry
	@echo "$(CYAN)Installing dependencies...$(RESET)"
	@cd $(SRC_DIR) && poetry install
	@echo "$(GREEN)Build complete!$(RESET)"

install: build ## Alias for build

#==============================================================================
# CLEAN
#==============================================================================

clean: ## Remove build artifacts and caches
	@echo "$(CYAN)Cleaning build artifacts...$(RESET)"
	@# Python cache files
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@find . -type f -name "*.pyo" -delete 2>/dev/null || true
	@find . -type f -name "*.pyd" -delete 2>/dev/null || true
	@# Test and lint caches
	@rm -rf .pytest_cache .mypy_cache .ruff_cache 2>/dev/null || true
	@rm -rf $(SRC_DIR)/.pytest_cache $(SRC_DIR)/.mypy_cache $(SRC_DIR)/.ruff_cache 2>/dev/null || true
	@# Build artifacts
	@rm -rf .eggs *.egg-info build dist 2>/dev/null || true
	@rm -rf $(SRC_DIR)/.eggs $(SRC_DIR)/*.egg-info $(SRC_DIR)/build $(SRC_DIR)/dist 2>/dev/null || true
	@echo "$(GREEN)Clean complete!$(RESET)"

clean-all: clean ## Deep clean including poetry.lock
	@echo "$(CYAN)Removing poetry.lock...$(RESET)"
	@rm -f $(SRC_DIR)/poetry.lock 2>/dev/null || true
	@echo "$(GREEN)Deep clean complete!$(RESET)"

#==============================================================================
# RUN
#==============================================================================

run: ## Run the restaurant agent
	@echo "$(CYAN)Starting Restaurant Agent...$(RESET)"
	@cd $(SRC_DIR) && $(PYTHON) main.py

debug: ## Run with debug logging enabled
	@echo "$(CYAN)Starting Restaurant Agent (DEBUG mode)...$(RESET)"
	@cd $(SRC_DIR) && DEBUG=1 $(PYTHON) main.py

#==============================================================================
# TEST & QUALITY
#==============================================================================

test: ## Run tests
	@echo "$(CYAN)Running tests...$(RESET)"
	@cd $(SRC_DIR) && $(PYTHON) -m pytest -v

test-quick: ## Run quick tests only
	@echo "$(CYAN)Running quick tests...$(RESET)"
	@cd $(SRC_DIR) && $(PYTHON) test_quick.py

lint: ## Run linter (ruff)
	@echo "$(CYAN)Running linter...$(RESET)"
	@cd $(SRC_DIR) && poetry run ruff check .

format: ## Format code (ruff)
	@echo "$(CYAN)Formatting code...$(RESET)"
	@cd $(SRC_DIR) && poetry run ruff format .

check: lint ## Run all checks (alias for lint)

#==============================================================================
# UTILITIES
#==============================================================================

shell: ## Open Poetry shell in src directory
	@cd $(SRC_DIR) && poetry shell

update: ## Update dependencies
	@echo "$(CYAN)Updating dependencies...$(RESET)"
	@cd $(SRC_DIR) && poetry update
	@echo "$(GREEN)Update complete!$(RESET)"

lock: ## Regenerate poetry.lock
	@echo "$(CYAN)Regenerating lock file...$(RESET)"
	@cd $(SRC_DIR) && poetry lock
	@echo "$(GREEN)Lock file regenerated!$(RESET)"

#==============================================================================
# COMPOUND TARGETS
#==============================================================================

all: clean build test ## Clean, build, and test

rebuild: clean build ## Alias for clean build

fresh: clean-all build ## Deep clean and fresh build
