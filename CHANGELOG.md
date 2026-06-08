# Changelog

All notable changes to the Agentic Engineering Standard are documented here.

This project maintains two version tracks:
- **Spec** (`spec-vX.Y`) — the AES standard itself (spec documents, schemas, examples)
- **CLI** (`cli-vX.Y.Z`) — the `aes` command-line tool

## [Unreleased]

## [spec-v1.5] / [cli-v0.13.0] — 2026-06-08

### Added
- **Verification gates** (spec/16-verification.md) — `.agent/verifiers/verifiers.yaml` defines reusable checks (`script`, `llm`, `composite`) and project-level gates. A **gate** binds a verifier to a trigger (`on_tool`, `after_phase`, `on_sentinel`) with `on_fail` semantics (`revise`/`block`/`escalate`). One primitive makes three previously-advisory surfaces enforceable: command phases (08), workflow conditions (05), and rules (15)
- **`verifiers.schema.json`** — JSON Schema (Draft 2020-12) for `verifiers.yaml`; `agent.schema.json` gains an additive `gates` array on commands and `workflow.schema.json` gains a `verify` field on transitions
- **Compilation** — `script` + `on_tool` gates compile to blocking Claude `PreToolUse` hooks in `.claude/hooks.json` (hard enforcement); `llm` audits, `after_phase`, and `on_sentinel` render as a `## Verification Gates` instruction section. Non-hook targets (Codex/Copilot/Cursor/Windsurf/OpenClaw) degrade every gate to instructions — the same fidelity ladder as lifecycle hooks
- **Validation** — `aes validate` checks verifier schema, composite cycles, unknown verifier references (in composites, gates, and workflow `verify`), and warns on missing scripts, `llm` verifiers bound `on_tool`, and `enforces` of unknown rules
- **Dogfooded** in `examples/ml-pipeline` — a `publish-ready` composite gate audits conventions then mechanically verifies metrics before `/train` can run the publish stage

## [cli-v0.12.1] — 2026-03-23

### Fixed
- **Japanese `/setup` template**: added missing "レジストリからスキルを発見" (Phase 4) — registry discovery was only in the English template since v0.11.0
- **English `/setup` template**: fixed duplicate "Phase 5" numbering (Review Workflow Commands → Phase 6)
- Renumbered all subsequent phases in both templates to 0–10 with no gaps

## [cli-v0.12.0] — 2026-03-23

### Added
- **Memory Discipline enforcement**: all 6 sync targets now receive a "Memory Discipline" section (MUST-level instructions for updating `.agent/memory/operations.md` during work sessions). Previously only hinted in CLAUDE.md footer
- **Instinct extraction in `/memory`**: new Phase 5 instructs agents to extract candidate instincts from sessions, promote validated candidates to active, and archive low-confidence instincts — completing the learning write path
- **Decision record creation in `/memory`**: new Phase 6 instructs agents to create `.agent/memory/decisions/dr-NNN-*.yaml` files for significant technical decisions
- **BOM update check in `/memory`**: Phase 3 now reminds agents to update `.agent/bom.yaml` when introducing new models, frameworks, tools, or data sources
- **Learning config in `/setup`**: new phase for reviewing `.agent/learning/config.yaml` thresholds (extraction, confidence, context loading)
- **Command inlining for Codex**: `aes sync -t codex` now inlines command runbooks (`/memory`, `/build`, `/train`, etc.) into AGENTS.md under a `# Commands` section
- **Command inlining for OpenClaw**: `aes sync -t openclaw` now inlines command runbooks into workspace AGENTS.md
- Shared `compose_commands_section()` and `compose_memory_discipline()` in composer for cross-target reuse

### Changed
- **Workflow command templates**: Memory and After Completion sections marked `(REQUIRED)` with MUST language; added verification gate ("Do NOT proceed until Activity Log entry is written")
- **Orchestrator template**: Operations Memory section marked `(REQUIRED)` with fresh-start detection
- **Instructions template**: added "Memory discipline" as a numbered Critical Rule (domain and generic paths)
- **Operations.md template**: header rewritten with `REQUIRED` callout and 4-step numbered instructions
- Refactored Claude target to use shared `compose_memory_discipline()` instead of inline code
- All template changes applied to both EN and JA locales

## [cli-v0.11.0] — 2026-03-22

### Added
- **Registry discovery in `/setup` and `/build`**: scaffolded commands now instruct agents to search the AES registry (`aes_search`, `aes_inspect`) for reusable skills/templates before building from scratch, and install approved packages via `aes_install`
- New "Discover Skills from Registry" phase in `/setup` scaffold (both domain and non-domain variants)
- "Next Steps" section in `/setup` scaffold guiding users to `/build` → `/run` after setup
- Registry discovery is `/setup`-only — `/build` assumes skills are already finalized

## [cli-v0.10.0] — 2026-03-22

### Changed
- **Assistant domain**: renamed from "24/7 messaging AI" to "24/7 autonomous agent" in init picker (EN + JA)
- **Assistant commands**: replaced `/converse` with `/build` (scaffold project) + `/run` (start autonomous loop), matching ML (`/build` + `/train`) and Research (`/build` + `/process`) pattern
- **Sync target display**: `aes init` summary now shows Codex and OpenClaw alongside Claude Code, Cursor, Copilot, and Windsurf
- Updated `instructions_description` in assistant domain and example/template instructions.md

## [cli-v0.9.0] — 2026-03-19

### Added
- **Per-project locale** — `.agent/local.yaml` gains optional `locale` field. Resolution chain is now: `--lang` flag > `AES_LANG` env > `.agent/local.yaml` locale > `~/.aes/config.yaml` > first-run prompt
- `get_project_locale()` in `global_config.py` reads project-level locale
- `aes init` scaffolds commented-out `locale` field in `local.yaml` and `local.example.yaml`
- 8 new tests for project locale resolution

## [spec-v1.4] / [cli-v0.8.0] — 2026-03-19

### Added
- **Lifecycle hooks** (spec/13-lifecycle.md) — platform-agnostic `.agent/lifecycle.yaml` with profile system (minimal|standard|strict), 6 event types (session start/end, pre/post tool use, heartbeat, error recovery), and compilation to all 6 sync targets. Claude compiles to `.claude/hooks.json`; Codex/Copilot/Windsurf emit behavioral instructions
- **Continuous learning** (spec/14-learning.md) — `.agent/learning/` with structured instincts (YAML with confidence scoring, 4-stage pipeline: extraction → validation → evolution → publishing). Active instincts injected into target context during sync as `## Learned Patterns`
- **Rules & conventions** (spec/15-rules.md) — `.agent/rules/` with `rules.yaml` manifest, language auto-detection, `${variable}` placeholder resolution from overrides, and per-platform compilation. Claude generates `.claude/rules/`; OpenClaw merges into SOUL.md/AGENTS.md; inline targets embed as `## Conventions`
- **Codex sync target** — `aes sync --target codex` generates `AGENTS.md` + `.agents/skills/<id>/SKILL.md` per-skill files with YAML frontmatter
- 4 new JSON schemas: `lifecycle.schema.json`, `instinct.schema.json`, `learning-config.schema.json`, `rules-config.schema.json`
- `agent.yaml` gains 3 optional properties: `lifecycle`, `learning`, `rules`
- `aes validate` checks lifecycle.yaml, learning config, instinct files, and rules config; warns on missing scripts, low-confidence active instincts, missing language dirs
- `aes inspect` displays Lifecycle (profile + hook count), Learning (extraction + instinct counts), Rules (languages + file count)
- `aes init` scaffolds lifecycle.yaml + scripts/ (all domains), learning/ (agent-integrated), rules/ with starter testing rule (all domains)
- Updated example: `examples/personal-assistant/` with lifecycle, learning (1 active instinct), and rules
- 29 new tests across 3 test files (lifecycle, learning, rules validation)

### Changed
- `AgentContext` gains 5 new fields: `lifecycle`, `learning_config`, `active_instincts`, `rules_config`, `rules_files`
- `_load_agent_context()` loads lifecycle, learning config, active instincts (sorted by confidence, capped by config), and rules with variable resolution
- All 6 sync targets (Claude, Cursor, Copilot, Windsurf, Codex, OpenClaw) updated to compile instincts and rules into output
- `DomainConfig` gains `scaffold_lifecycle`, `scaffold_learning`, `scaffold_rules`, `lifecycle_profile` fields
- Bump spec version to 1.4, CLI version to 0.8.0

## [spec-v1.3] / [cli-v0.7.0] — 2026-03-19

### Added
- **OpenClaw sync target** — `aes sync --target openclaw` generates a complete `.openclaw/` directory (openclaw.json, workspace Markdown files, SKILL.md, OpenShell policy.yaml) for the OpenClaw 24/7 agent framework (24+ messaging platforms)
- **Assistant domain** — new "Assistant" project type under agent-integrated mode for personal AI assistants; `aes init` interactive picker gains this option
- **Schema extensions** — `agent.yaml` gains 7 new optional top-level sections: `identity` (persona, name, emoji), `model` (provider, fallback chain), `agents` (multi-agent declarations), `sandbox` (container config), `heartbeat` (autonomous scheduler), `channels` (messaging platforms), `mcp_servers` (top-level MCP server declarations)
- **Permissions extensions** — `permissions.yaml` gains `filesystem` (read_only/read_write paths, enforcement mode) and `tools` (approval_mode, assurance_levels) sections for OpenShell policy mapping
- **Skill extensions** — `skill.yaml` gains `requires` (bins, env, config, os), `primary_env`, `emoji`, `license`, `user_invocable`, and `mcp_server` fields for the Agent Skills standard
- **Sync-time enforcement** — OpenClaw target errors with clear messages when critical sections (identity, model) are missing, warns on missing channels; other targets gracefully skip incompatible projects
- New reference example: `examples/personal-assistant/`
- New template: `templates/assistant/`
- New test file: `tests/test_openclaw_target.py` (12 tests)
- **Website restructure** — dedicated `/how-it-works` and `/examples` pages; updated nav with tab-style navigation and active state; "Sync Everywhere" section showcasing all 5 targets with real logos; tool logo PNGs (Claude, Copilot, OpenClaw) and Windsurf SVG; stats updated to 5 tools / 5 templates / 24/7 agents; ~65 new i18n keys (EN + JA)

### Changed
- `_load_agent_context()` now extracts extended skill metadata (version, emoji, requires, primary_env, license, user_invocable, mcp_server) from skill manifests
- `aes sync` (all-targets mode) gracefully skips targets that raise validation errors instead of crashing
- `aes status` gracefully skips incompatible targets
- Bump spec version to 1.3, CLI version to 0.7.0
- Website version badge updated from v1.2 to v1.3; CSS cache bumped to v=16

## [spec-v1.2] / [cli-v0.6.0] — 2026-03-18

### Added
- **AI Bill of Materials** (`bom.yaml`) — new spec doc (11-bom.md) and schema for tracking models, frameworks, tools, and data sources used by agents
- **Decision records** — structured decision records in `.agent/memory/decisions/*.yaml` with new spec doc (12-decision-records.md) and schema
- **Extended manifest** — `agent.yaml` gains `models`, `provenance`, and `interop` sections
- **Policy extensions** — `permissions.yaml` gains `network`, `process`, `inference`, and `data` policy sections
- **Package manifests** — `aes publish` generates `aes-manifest.json` with SHA256 digests
- `aes bom` command for generating and inspecting AI Bills of Materials
- `aes upgrade` command with 1.1→1.2 migration support
- `aes inspect` now displays extended manifest fields (models, provenance, interop)

### Changed
- `aes sync` (Claude target) only includes "Memory Management" section when the project declares a `/memory` command
- Bump spec version to 1.2, CLI version to 0.6.0
- Update website to v1.2: mobile hamburger nav, visual polish (card hover effects, gradient accents), improved Japanese translations
- Update GETTING-STARTED.md and README.md with BOM and decision record documentation

## [spec-v1.1] / [cli-v0.5.0] — 2026-03-17

### Added
- Add `/memory` command — cross-domain command that reviews conversation context and saves learnings to `.agent/memory/`. Scaffolded for all project types by `aes init`
- Add "Cross-Domain Commands" section to spec 08 (commands)
- Add `/memory` command documentation to spec 07 (memory), including lifecycle step 5
- Add "Memory Management" auto-trigger instruction to Claude sync target (CLAUDE.md)
- Add Japanese localization for `/memory` command runbook

### Changed
- Bump spec version to 1.1 (additive: new cross-domain command pattern)

## [cli-v0.4.3] — 2026-03-14

### Added
- Add `/build` command to all framework-based project types (API, Web app, CLI, Library, Frontend) — previously only domain types (ML, Web, DevOps, Research) and the generic fallback had workflow commands
- Add upgrade instructions to README, CLI README, and Getting Started guide

### Fixed
- Fix test suite locale isolation — tests now force `AES_LANG=en` via conftest fixture so they pass regardless of user's `~/.aes/config.yaml` locale setting

## [cli-v0.4.2] — 2026-03-14

### Changed
- Recommend `pipx` as primary install method across all docs, landing page, and CLI hints (PEP 668 compatibility)
- Keep `pip` as fallback for virtual environment users

## [cli-v0.4.1] — 2026-03-14

### Security
- Fix XSS in dashboard token revoke button (inline JS context)
- Fix path traversal in `aes sync` — validate all paths from agent.yaml before read/write
- Fix tarball extraction to reject symlinks and hardlinks
- Add registry URL validation to prevent SSRF via `AES_REGISTRY_URL`
- Restrict `PUT /index.json` to admin scope; server auto-updates index on package publish
- Fix IPv6 parsing in registry `clientIP()` — use `net.SplitHostPort` + `IsLoopback()`
- Use constant-time comparison for CSRF token validation
- Sanitize command/skill IDs in sync targets to prevent path separator injection
- Remove internal error details from user-facing messages (web + registry)
- Add `HttpOnly`/`Secure`/`SameSite` to OAuth state cookie clearing
- Wrap HTTP errors in CLI to prevent token leakage in tracebacks
- Add `.env`, `*.pem`, `*.key`, `secrets/**` to default publish exclusions
- Increase OAuth state entropy from 128-bit to 256-bit

### Changed
- Server auto-updates `index.json` on package publish via `X-AES-*` headers
- CLI no longer calls `PUT /index.json` directly — metadata sent as headers on package PUT

## [cli-v0.4.0] — 2026-03-14

### Added
- **i18n support**: First-run interactive language selection (English / Japanese)
- All CLI output (prompts, status messages, errors, labels) translated to Japanese
- Japanese scaffold templates for generated `.agent/` content (instructions, skills, orchestrator, commands, operations)
- Japanese domain configs for ML, Web, DevOps, and Research domains
- Global user config at `~/.aes/config.yaml` for persisting language preference
- Language override via `AES_LANG` environment variable or hidden `--lang` flag
- `aes inspect` supports remote registry packages (`aes inspect deploy`, `aes inspect deploy@1.0.0`)
- `aes search` adds `--sort-by` (name/latest/version), `--limit N`, and `--verbose`/`-v` options
- Add file-watching token reload for registry server
- Add private package support and `--visibility` flag to `aes publish`
- Add MCP server (`aes-mcp`) as core dependency
- Add `aes status` command for sync status diffing
- Add interactive target selection prompt to `aes sync`
- Add smart project detection (language, framework) to `aes init`
- Add Dev-Assist / Agent-Integrated mode picker to `aes init`
- Add Research domain to `aes init`
- Add workflow commands and operations memory scaffolding
- Sync skills as separate Claude slash commands under `.claude/commands/skills/`
- Fall back to DEV_ASSIST_BASE_CONFIG for unknown domains
- Bump minimum Python to 3.10+

### Spec
- Add AES file format reference to instructions.md template
- Add workflow command runbooks and operations.md stage tracker
- Unify operations.md into chronological log with Read Cursor

## [cli-v0.1.0] — 2026-03-04

Initial release of the AES CLI.

### Added
- `aes init` — scaffold an AES project (ML, Web, DevOps domains)
- `aes validate` — validate `.agent/` files against JSON Schemas
- `aes inspect` — inspect AES project structure
- `aes sync` — sync to tool-specific formats (Claude, Cursor, Copilot, Windsurf)
- `aes publish` — publish skills/templates to AES registry
- `aes install` — install skills from registry or local tarballs
- `aes search` — search the AES registry

## [spec-v1.0] — 2026-03-04

Initial release of the Agentic Engineering Standard.

### Added
- 10 specification documents (01-manifest through 10-llm-context)
- JSON Schemas for agent, skill, workflow, registry, permissions (draft 2020-12)
- 3 reference examples (ml-pipeline, web-app, devops)
- 3 domain templates (ml, web, devops)
- Semver-based version resolution for registry packages
