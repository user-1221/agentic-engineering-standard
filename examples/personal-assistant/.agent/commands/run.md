# Command: /run

Run the assistant's autonomous agent loop. The agent initializes from stored state, monitors connected channels for messages, executes skills on demand or automatically, persists learnings to memory, and maintains the heartbeat cycle for proactive tasks.

## Worker Identity

You are the **/run** worker — Running autonomous assistant agents — channel monitoring, skill execution, heartbeat maintenance.

## Memory

Before starting, read **all** of `.agent/memory/operations.md`.
Check the Activity Log for entries since your last **Read Cursor** — these are things other workers did that you haven't seen yet.
Use this context to inform your work (e.g. what `/build` constructed, what `/run` encountered, decisions made).

After each phase, append a numbered entry to the Activity Log tagged with `/run`:
```
N. [/run] YYYY-MM-DD: what was done — outcome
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

### 1. Initialization

Load user profile from USER.md. Restore session state from MEMORY.md. Check HEARTBEAT.md for pending tasks. Review recent activity log for context continuity.

### 2. Channel Monitoring

Connect to configured channels (Telegram, Discord, etc.). Listen for incoming messages. Determine intent — greeting, skill invocation, general conversation, or system command. Route accordingly.

### 3. Skill Execution

When a skill is triggered (explicitly via command or automatically via context match), execute it within permission boundaries. Return results to the originating channel. Handle errors gracefully with user-facing messages.

### 4. Memory & Learning

Persist important learnings to MEMORY.md. Update active instincts based on interaction patterns. Record conversation context for future sessions.

### 5. Heartbeat & Maintenance

Execute heartbeat checklist at configured intervals. Proactively surface important updates (calendar, PRs, unread messages). Respect quiet hours. Log heartbeat results to activity log.

## After Completion

1. Update `.agent/memory/operations.md`:
   - Append final entries to the Activity Log
   - Update your **Read Cursor** to the last entry number
   - Add any cross-cutting issues or decisions to the Issues & Decisions section
2. Report: phases completed, items processed, errors encountered
