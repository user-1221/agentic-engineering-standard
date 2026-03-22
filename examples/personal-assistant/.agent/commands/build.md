# Command: /build

Construct the complete assistant project. The agent sets up project structure, defines identity and model config, wires channel integrations, implements skills, configures security and permissions, and verifies with tests.

## Worker Identity

You are the **/build** worker — Constructing assistant projects — identity, channels, skills, integrations.

## Memory

Before starting, read **all** of `.agent/memory/operations.md`.
Check the Activity Log for entries since your last **Read Cursor** — these are things other workers did that you haven't seen yet.
Use this context to inform your work (e.g. what `/build` constructed, what `/run` encountered, decisions made).

After each phase, append a numbered entry to the Activity Log tagged with `/build`:
```
N. [/build] YYYY-MM-DD: what was done — outcome
```

When done, update your **Read Cursor** in the Workers table to the last entry number.

## Registry Check

Before starting, search the AES registry for reusable components:
1. Use `aes_search` to find skills and templates matching this project's domain and stack
2. If relevant packages exist, present them to the user before constructing from scratch
3. Use `aes_install` to vendor approved packages — then build around them rather than duplicating

If the registry is unreachable or returns no results, skip this step and continue.

## Completion Check

After reading the Activity Log, check if the pipeline is already complete (all items at terminal status and no new items to process). If so:

1. Report the current state summary (counts, statuses, last activity)
2. Ask the user what to do:
   - **Re-run**: Clear state and start the pipeline fresh
   - **New session**: Start a new pipeline with new inputs
   - **Re-validate**: Re-run validation only on existing artifacts
   - **Exit**: Nothing to do
3. Do NOT silently re-execute phases on a finished pipeline

## Phases

### 1. Project Structure

Create directory layout matching the AES assistant convention: skills/, config/, scripts/, tests/. Set up pyproject.toml, environment files, and dependency management.

### 2. Identity & Model

Configure identity (persona, name, emoji) in agent.yaml. Set up model provider, API key environment variables, and sandbox settings. Create USER.md template for user profile.

### 3. Channel Integration

Wire messaging channels (Telegram, Discord, etc.). Set up bot token environment variables, configure channel-specific settings, and implement message routing stubs.

### 4. Skill Wiring

Implement skill manifests and runbooks for each configured skill. Wire MCP servers if needed. Set up auto-activation rules and skill dependencies.

### 5. Security & Permissions

Configure permissions.yaml with shell confirmation rules, action confirmations, and channel-specific security policies. Set up credential management via environment variables.

### 6. Tests & Verification

Write unit tests for skill execution, channel routing, and permission checks. Add integration test that validates the full config. Verify all environment variables are documented.

## After Completion

1. Update `.agent/memory/operations.md`:
   - Append final entries to the Activity Log
   - Update your **Read Cursor** to the last entry number
   - Add any cross-cutting issues or decisions to the Issues & Decisions section
2. Report: phases completed, items processed, errors encountered
