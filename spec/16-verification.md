# 16 — Verification: Enforceable Gates

Verifiers turn "the agent *should*…" into "the agent *must*, checked." A verifier is a named, reusable check; a gate binds that check to a point in a command, a workflow transition, or a tool call, and decides what happens when it fails. Where a sync target supports runtime hooks, a script verifier compiles to a gate that *blocks the action* — enforcement that a growing context window cannot dilute. Where it does not, the same verifier degrades to a self-check instruction. Verifiers are defined once in `.agent/verifiers/` and compiled to every target.

## Motivation

AES has three surfaces that, until now, only *advise*:

| Surface | Spec | Enforcement before this spec |
|---------|------|------------------------------|
| Command phases (`Phase 4: DO NOT SKIP`) | [08](08-commands.md) | Advisory text — the agent may skip it |
| Workflow conditions (`quality_score >= 0.30`) | [05](05-workflows.md) | A natural-language string the agent self-grades |
| Rules (`min_coverage: 90`) | [15](15-rules.md) | Advisory by design — "permissions are enforced, rules are advisory" |

All three degrade the same way: as a session's context grows, instructions and negative constraints buried in a large prompt lose attention ("attention decay"), and the agent stops honoring them. Re-stating the rules more emphatically does not fix this — it adds more prompt to dilute.

The fix is not per-command prompt engineering. It is one new primitive — the **verifier** — plus a single binding mechanism — the **gate** — that makes any of the three surfaces enforceable. A verifier expressed as code does not read the context, so it cannot be diluted by it.

- **One concept, three surfaces** — the same verifier library upgrades commands, workflows, and rules
- **Decompose, then gate** — a large task is split into steps, each ending at a gate that re-asserts only the rules relevant to that step (locality beats a monolithic prompt)
- **Deterministic where it counts** — script verifiers compile to blocking runtime hooks on targets that support them
- **Portable** — define once; compile to Claude Code, OpenClaw, Cursor, Codex, Copilot, and Windsurf at the fidelity each allows

## The Three Tiers of Enforcement

A verification pipeline mirrors the prompt-chaining pattern — *do the work → check the work → gate the result* — but AES labels each stage by the **strength** of its enforcement, because only the last is immune to context dilution.

| Tier | Verifier `kind` | What it is | Beats dilution by | Enforcement |
|------|-----------------|------------|-------------------|-------------|
| ① Structural | (the gate itself) | The work is split into steps, each ending at a gate | **Locality** — each gate names only its own rules | Soft (model compliance) |
| ② Audit | `llm` | A critique step that emits PASS / FAIL, ideally in a fresh-context subagent | **Isolation** — a clean context cannot inherit the dilution | Medium (model compliance) |
| ③ Mechanical | `script` | A program whose exit code or JSON verdict is the gate | **Immunity** — code does not read the context | **Hard** (blocks at runtime) |

Only tier ③ is *truly* enforced. Tiers ① and ② **reduce** dilution; tier ③ **eliminates** it for whatever can be expressed as code. Design accordingly: put genuinely load-bearing constraints in a `script`, use `llm` for judgements that resist codification, and never label an `llm` verifier as if it were deterministic.

A `composite` verifier chains tiers into one named, reusable unit — e.g. *audit (llm) then metrics check (script)*, stopping at the first failure. This is the direct expression of an *output → prompt-check → mechanical-check* pipeline.

## Location

`.agent/verifiers/` — all verifier definitions and their scripts live here.

```
.agent/verifiers/
  verifiers.yaml          # Verifier definitions + project-level gates (this spec)
  check_metrics.py        # A script verifier's implementation
  no_secrets.sh           # Another script verifier
```

Verifier scripts may also live in `.agent/scripts/` (shared with lifecycle hooks). The directory is a convention; the `command` field is the source of truth for where a script lives.

## Format

`verifiers.yaml` is validated against `schemas/verifiers.schema.json`.

```yaml
# .agent/verifiers/verifiers.yaml
apiVersion: aes/v1
kind: Verifiers

# ── Reusable checks ───────────────────────────────────────
verifiers:

  # Tier ③ — mechanical, deterministic
  - id: metrics-beat-baseline
    description: Best experiment clears the quality gate and beats baseline
    enforces: model-quality            # optional: a rule id from rules.yaml
    check:
      kind: script
      command: python .agent/verifiers/check_metrics.py
      pass_when: exit_zero             # exit_zero | json_pass
      timeout_seconds: 30
    on_fail:
      action: revise                   # revise | block | escalate
      max_retries: 2
      message: "Metrics below gate — return to Phase 5 (Iterate) before publishing."

  # Tier ③ — mechanical, structured verdict
  - id: no-secrets-in-diff
    description: No credential-shaped strings in the staged diff
    enforces: security
    check:
      kind: script
      command: bash .agent/verifiers/no_secrets.sh
      pass_when: json_pass             # stdout: {"pass": false, "reasons": [...]}
    on_fail:
      action: block                    # hard stop — never proceed with a leaked secret

  # Tier ② — audit, fresh context
  - id: rules-followed
    description: Changes comply with the named conventions
    check:
      kind: llm
      auditor: subagent                # inline | subagent
      prompt: >
        Audit the changes against the listed rules. They are the ONLY
        constraints. Output a JSON verdict: {"pass": bool, "reasons": [...]}.
      rules: [security, coding-style]
    on_fail:
      action: revise
      max_retries: 1

  # Tier ①+②+③ — a chained pipeline as one verifier
  - id: publish-ready
    description: Audit then mechanically verify before any publish
    check:
      kind: composite
      mode: sequence                   # all | sequence (stop at first fail)
      verifiers: [rules-followed, metrics-beat-baseline]

# ── Project-level gates (apply regardless of command) ─────
gates:
  - verifier: no-secrets-in-diff
    on_tool: "Bash: git commit*"       # hard gate on every commit
    description: Block any commit that would leak a secret
```

## Verifier Kinds

### `script` (tier ③)

Runs a program. Its result is the gate. Two contracts:

| `pass_when` | PASS when | Failure detail |
|-------------|-----------|----------------|
| `exit_zero` | process exits `0` | non-zero exit; `stderr` is surfaced to the agent |
| `json_pass` | stdout is `{"pass": true, ...}` | `{"pass": false, "reasons": [...]}`; `reasons` are surfaced to the agent |

`json_pass` is preferred for any check that can explain *why* it failed — the `reasons` array feeds directly into the `revise` loop, so the agent fixes the actual problem instead of guessing. A verifier that times out (`timeout_seconds`) is treated as FAIL.

Script verifiers are the only kind that can be **hard-enforced** (compiled to a blocking hook).

### `llm` (tier ②)

An auditor. The `prompt` directs a model to judge the output and emit a structured `{"pass": bool, "reasons": [...]}` verdict. `rules` names the conventions to audit against — they are injected into the auditor's context so the audit is local and explicit.

- `auditor: inline` — the same agent critiques its own output in the current context. Cheapest; weakest (it carries the dilution it is trying to catch).
- `auditor: subagent` — a fresh-context auditor receives only *rules + output*, none of the session's accumulated context. This is the high-fidelity option and the closest analogue to a dedicated "evaluator" prompt in a chain.

An `llm` verifier is **never hard-enforced.** It cannot run inside a shell hook deterministically, so on every target it compiles to an instruction (a critique phase or a subagent dispatch). It is a context-isolation technique, not a runtime gate. Binding an `llm` verifier with `on_tool` is a validation warning.

### `composite` (tier ①–③)

Composes other verifiers by id into one reusable unit.

- `mode: all` — run every sub-verifier; FAIL if any fail. Use for independent checks.
- `mode: sequence` — run in order; stop at the first FAIL. Use to put a cheap `llm` self-check before an expensive `script`, or to enforce an order (audit, *then* mechanical check).

Each sub-verifier compiles per its own kind, so a composite of `[llm, script]` yields a critique phase **and** a blocking hook. Composites must not reference themselves (cycles are a validation error).

## `on_fail` Semantics

| `action` | Behavior | Termination |
|----------|----------|-------------|
| `revise` | Surface the failure detail and re-do the step | After `max_retries`, falls through to `escalate` |
| `block` | Hard-stop the triggering action; do not proceed | Terminal for this action |
| `escalate` | Stop and hand off to the user | Terminal |

`revise` is the self-correction loop, and it is **bounded** — it never retries forever. When retries are exhausted it behaves as `escalate`, so a verifier the agent genuinely cannot satisfy surfaces to a human instead of spinning. `on_fail` may be set on the verifier (a default) and overridden per gate.

## Gates: Binding Verifiers

A **gate** binds a verifier to a *trigger*. The trigger determines both *when the check fires* and *how strongly it is enforced*.

| Trigger | Fires | Enforcement | Use when |
|---------|-------|-------------|----------|
| `on_tool: "<matcher>"` | Before a matching tool call | **Hard** — compiles to a blocking hook | The step boundary coincides with a real action (commit, deploy, publish, write) |
| `after_phase: <n>` | At a command-runbook phase boundary | Soft — compiles to a checkpoint instruction | The step has no natural tool action |
| `on_sentinel: "<name>"` | When the agent signals `aes gate <name>` | Medium — a hook verifies the marker | You want a named, agent-driven checkpoint that is still hook-checked |

A gate references exactly one trigger and one verifier. Hard enforcement requires a real action to hang on — Claude Code has no "phase finished" event — so the strongest gates attach to the *consequential* tool calls a step ends with, which the important ones usually do.

Gates live at the scope they govern:

### On commands (spec/08)

Declared in the command's registration in `agent.yaml`:

```yaml
commands:
  - id: train
    path: commands/train.md
    gates:
      - verifier: publish-ready
        on_tool: "Bash: python scripts/run.py --stage publish*"
      - verifier: rules-followed
        after_phase: 4                 # checkpoint after "Analyze Results"
```

### On workflow transitions (spec/05)

A transition's `conditions` are natural language; `verify` makes them mechanical. On failure the transition routes to `on_failure` as before:

```yaml
transitions:
  - from: trained
    to: packaged
    skill: package
    conditions: ["Best experiment beats baseline"]
    verify: metrics-beat-baseline      # mechanically checks the condition
    on_failure: rejected
```

### On rules (spec/15)

Rules stay advisory unless a verifier enforces one. The verifier names the rule via `enforces` (traceability), and a gate with a tool trigger makes it real:

```yaml
# in verifiers.yaml
gates:
  - verifier: no-secrets-in-diff       # enforces: security
    on_tool: "Bash: git commit*"
```

The `security` rule is now enforced on every commit. This is the bridge between spec/15's advisory rules and runtime enforcement: a rule becomes a *checked* rule precisely when a verifier is gated to it.

### Project-level gates

Gates with no owning command — e.g. "no secret in any commit, ever" — are declared under the top-level `gates:` key in `verifiers.yaml` (shown above). They apply across the whole project.

## Worked Example: `/train`

The reference `examples/ml-pipeline/.agent/commands/train.md` has `## Phase 4: Analyze Results (DO NOT SKIP)` and `## Phase 6: Package and Publish`. "DO NOT SKIP" is a plea with no teeth — nothing stops the agent skipping straight to publish. With a gate:

1. `metrics-beat-baseline` (script) is defined in `verifiers.yaml`.
2. The `/train` command binds it with `on_tool: "Bash: python scripts/run.py --stage publish*"`.
3. `aes sync -t claude` compiles the gate to a blocking `PreToolUse` hook.
4. The agent now **cannot run the publish stage** until `check_metrics.py` exits `0`. The plea became a closed gate.

Wrapping it as the `publish-ready` composite adds an `llm` audit (`rules-followed`) *before* the mechanical check, so the agent self-corrects against conventions first and is then hard-stopped on metrics — the full *do → audit → mechanically gate* pipeline, declared once.

## Compilation Targets

`aes sync` compiles each gate to the strongest mechanism the target supports, degrading to instructions otherwise. This is the same fidelity ladder as [13-lifecycle.md](13-lifecycle.md) — a gate is a higher-level, purpose-built abstraction that compiles **down to a lifecycle hook**.

| Target | `script` gate (`on_tool`) | `llm` verifier | `composite` | Enforcement |
|--------|---------------------------|----------------|-------------|-------------|
| Claude Code | `PreToolUse`/`PostToolUse` entry in `.claude/hooks.json` | Subagent dispatch or inline critique phase | Each part per its kind, in order | **Hard** for script tool-gates |
| OpenClaw | Gateway middleware on the tool call | Inline / subagent critique | Per-kind, in order | **Hard** for script tool-gates |
| Cursor | Automation rule | Inline critique rule | Per-kind | Partial |
| Codex | `## Gates` instruction in `AGENTS.md` | Inline critique instruction | Instruction sequence | Soft |
| Copilot | Inline instruction | Inline instruction | Instruction sequence | Soft |
| Windsurf | Inline instruction | Inline instruction | Instruction sequence | Soft |

`after_phase` and `on_sentinel` gates compile to checkpoint instructions in the command runbook on every target; `on_sentinel` additionally emits a marker-checking hook on hook-capable targets.

### How a script tool-gate compiles (Claude Code)

This gate:

```yaml
gates:
  - verifier: metrics-beat-baseline    # check.command: python .agent/verifiers/check_metrics.py
    on_tool: "Bash: python scripts/run.py --stage publish*"
```

becomes an entry in `.claude/hooks.json`:

```json
{
  "type": "command",
  "event": "PreToolUse",
  "toolNames": ["Bash"],
  "command": "python .agent/verifiers/check_metrics.py --gate metrics-beat-baseline"
}
```

The hook blocks the tool call when the verifier script **exits non-zero**, and feeds the failure detail back to the agent — `stderr`, or the `reasons` array from a `json_pass` verdict. `on_fail.action` shapes the recovery: `block` denies and stops, `revise` denies and instructs a retry, `escalate` denies and asks the user. The command-string portion of `on_tool` is compiled into the matcher the hook script uses to decide whether this invocation is the gated one.

> **Exit code is the gate.** At the hook layer, blocking is driven by the process exit status, not by parsing stdout. A `script` verifier wired to an `on_tool` gate must therefore signal failure with a non-zero exit code regardless of `pass_when`. The `pass_when: json_pass` contract enriches *what the agent is told* (structured `reasons`) and feeds the `revise` loop — it does not, by itself, block the action. Verifiers authored for `on_tool` gates should print their JSON verdict (if any) **and** exit non-zero on failure.

## Validation Rules

`aes validate` checks the following when `.agent/verifiers/` is present. The directory is optional — projects without it still validate.

| Rule | Severity | Description |
|------|----------|-------------|
| `verifiers.yaml` parses as valid YAML | Error | Manifest must be syntactically valid |
| `apiVersion` is `aes/v1` and `kind` is `Verifiers` | Error | Must match the expected document type |
| Verifier `id` is unique and kebab-case | Error | `^[a-z][a-z0-9-]*$`, no duplicates |
| `check.kind` is `script`, `llm`, or `composite` | Error | Unknown kinds are rejected |
| `script` has `command` + `pass_when` | Error | `pass_when` ∈ {`exit_zero`, `json_pass`} |
| `llm` has `prompt` | Error | `auditor` ∈ {`inline`, `subagent`} |
| `composite` has `mode` + non-empty `verifiers` | Error | `mode` ∈ {`all`, `sequence`} |
| Composite members reference existing verifiers; no cycles | Error | A composite may not reference itself transitively |
| Every gate references an existing verifier | Error | `gate.verifier` must resolve |
| Each gate declares exactly one trigger | Error | Exactly one of `on_tool`, `after_phase`, `on_sentinel` |
| `on_fail.action` ∈ {`revise`, `block`, `escalate`} | Error | `max_retries` ≥ 0 |
| Referenced script files exist | Warning | Like lifecycle, the `command`'s script should be present |
| `enforces` names an existing rule | Warning | Vendored verifiers may reference rules not in this project |
| `llm` verifier bound with `on_tool` | Warning | An `llm` verifier cannot be hard-enforced in a hook; it degrades to an instruction |
| `after_phase` exceeds the bound command's phase count | Warning | Likely a typo |

## Relationship to Other Specs

- **[13-lifecycle.md](13-lifecycle.md)** — Verifiers compile *down to* lifecycle hooks. A script tool-gate is sugar over a `pre_tool_use` hook with a pass/fail contract, a reusable check library, and `revise`/`escalate` retry semantics. `lifecycle.yaml` remains the general escape hatch (run any script at any event); `verifiers.yaml` is the structured, gate-shaped layer above it.
- **[06-permissions.md](06-permissions.md)** — Permissions are *static* allow/deny lists evaluated against a tool call's shape (path, command pattern). Verifiers are *dynamic* checks that compute a verdict from project state (test results, metrics, the actual diff). Permissions decide if an action is *allowed*; verifiers decide if its *result is acceptable*. They compose — a commit may be permitted yet still blocked by a `no-secrets-in-diff` gate.
- **[15-rules.md](15-rules.md)** — Rules define what an agent *should* do (advisory). A verifier with `enforces: <rule>`, bound by a gate, turns a specific rule into one that is *checked*. Not every rule needs a verifier — only those worth enforcing mechanically.
- **[08-commands.md](08-commands.md)** — Commands decompose work into phases; gates attach verifiers to phase boundaries and to the consequential tool calls those phases end with. The `Analysis Phase (DO NOT SKIP)` pattern becomes a real gate.
- **[05-workflows.md](05-workflows.md)** — A transition's `verify` field mechanically checks its natural-language `conditions`, routing to `on_failure` when the verifier fails. This makes state-machine guards enforceable rather than self-graded.
