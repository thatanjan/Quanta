# Contributing to Quanta

Before you start, read the [developer docs](code_docs/README.md), especially the ground rules in [architecture.md](code_docs/architecture.md).

> [!IMPORTANT]
> **Agentic coding is welcome. Vibe coding is not.**
>
> Using AI tools to write, refactor or test code is fine. Accepting code
> you have not read, run or understood is not. You own every line you
> submit: review it, test it on real hardware where it matters, and be able
> to explain every change in the review.

## Workflow

1. Open an issue first for larger changes, so we can agree on the approach.
2. Keep changes small and focused. One feature or fix per pull request.
3. Follow the layer rules: no GTK in `core/` or `backend/`, and no imports
   from `features/` into `shared/`.
4. Format and test before you push:

   ```bash
   make format   # apply ruff formatting
   make check    # fail if formatting differs
   make test     # run the test suite
   make hooks    # enable the pre-push hook (once per clone)
   ```

5. Use [Conventional Commits](https://www.conventionalcommits.org/) for
   commit messages, for example `feat(monitor): add HDR badge`.
6. Describe what changed and why, and how you tested it.

## 📚 Documentation

- [Developer docs](code_docs/README.md): architecture, repository layout,
  how to change things, development workflow.
- [Monitor Control code structure](code_docs/monitor/code-structure.md):
  file map, key symbols, DDC safety notes.