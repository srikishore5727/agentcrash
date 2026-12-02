# Changelog

All notable changes to this project are documented here. The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [3.0.0] - 2026-12-02

### Added

- Real-time Agent Lab with three instrumented agents (refund, loop, stale cache)
- GDB-style debugger: breakpoints on step/tool, step-over, watch variables, live input patching
- Contract engine with C1–C5 deterministic detectors and an honest fallback
- Causal lineage graph with first-divergence highlighting
- Checkpoint replay with idempotency gate and approval workflow
- Kill switch for runaway agents
- In-process SDK, remote Python client and language-agnostic HTTP ingest
- Runnable demo agents (`examples/refund_agent.py`, `examples/travel_agent.py`)
- Full documentation: beginner guide, builder playbook, cheatsheet, demo script, PDF handbook
- Optional API-key authentication, CORS restriction and secret redaction
- Dockerfile, deployment blueprints and CI

### Changed

- `@traced` now binds arguments to parameter names and flattens dict outputs for lineage analysis
- Updated positioning from observability to AI agent debugging & recovery

## [2.0.0] - 2026-12-01

### Added

- Initial AgentCrash MVP: FastAPI + SQLite + React dashboard
- Event recorder, timeline, step inspector, root cause, replay, loop detection
