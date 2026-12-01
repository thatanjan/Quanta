RUFF := .venv/bin/ruff

.PHONY: format check test hooks

format: ## Rewrite Python files in place
	$(RUFF) format src tests

check: ## Fail if any file would be reformatted
	$(RUFF) format --check src tests

test: ## Run the test suite
	.venv/bin/pytest -q

hooks: ## Use the versioned .githooks directory
	git config core.hooksPath .githooks
	chmod +x .githooks/*
	@echo "git hooks enabled (.githooks)"
