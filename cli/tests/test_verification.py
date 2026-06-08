"""Tests for verifiers.yaml: schema, cross-reference validation, and sync compilation."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from aes.__main__ import cli
from aes.validator import validate_file, validate_agent_dir


# ── Schema validation (verifiers.yaml document) ──────────────────────────

@pytest.fixture
def tmp_verifiers(tmp_path):
    def _write(data):
        p = tmp_path / "verifiers.yaml"
        p.write_text(yaml.dump(data, default_flow_style=False))
        return p
    return _write


class TestVerifiersSchema:
    def test_valid_all_kinds(self, tmp_verifiers):
        result = validate_file(tmp_verifiers({
            "apiVersion": "aes/v1",
            "kind": "Verifiers",
            "verifiers": [
                {"id": "audit",
                 "check": {"kind": "llm", "auditor": "subagent",
                           "prompt": "Audit. PASS/FAIL", "rules": ["security"]}},
                {"id": "metrics",
                 "check": {"kind": "script", "command": "python check.py",
                           "pass_when": "exit_zero"},
                 "on_fail": {"action": "revise", "max_retries": 2}},
                {"id": "publish-ready",
                 "check": {"kind": "composite", "mode": "sequence",
                           "verifiers": ["audit", "metrics"]}},
            ],
            "gates": [{"verifier": "metrics", "on_tool": "Bash: git push*"}],
        }), "verifiers")
        assert result.valid, result.errors

    def test_script_requires_pass_when(self, tmp_verifiers):
        result = validate_file(tmp_verifiers({
            "apiVersion": "aes/v1", "kind": "Verifiers",
            "verifiers": [{"id": "x", "check": {"kind": "script", "command": "y"}}],
        }), "verifiers")
        assert not result.valid

    def test_gate_requires_exactly_one_trigger(self, tmp_verifiers):
        result = validate_file(tmp_verifiers({
            "apiVersion": "aes/v1", "kind": "Verifiers",
            "verifiers": [{"id": "x", "check": {"kind": "script", "command": "y",
                                                "pass_when": "exit_zero"}}],
            "gates": [{"verifier": "x", "on_tool": "Edit", "after_phase": 2}],
        }), "verifiers")
        assert not result.valid

    def test_gate_no_trigger_rejected(self, tmp_verifiers):
        result = validate_file(tmp_verifiers({
            "apiVersion": "aes/v1", "kind": "Verifiers",
            "verifiers": [{"id": "x", "check": {"kind": "script", "command": "y",
                                                "pass_when": "exit_zero"}}],
            "gates": [{"verifier": "x"}],
        }), "verifiers")
        assert not result.valid

    def test_bad_id_casing_rejected(self, tmp_verifiers):
        result = validate_file(tmp_verifiers({
            "apiVersion": "aes/v1", "kind": "Verifiers",
            "verifiers": [{"id": "Bad_ID", "check": {"kind": "script", "command": "y",
                                                     "pass_when": "exit_zero"}}],
        }), "verifiers")
        assert not result.valid

    def test_wrong_kind_rejected(self, tmp_verifiers):
        result = validate_file(tmp_verifiers({
            "apiVersion": "aes/v1", "kind": "Rules", "verifiers": [],
        }), "verifiers")
        assert not result.valid


# ── Cross-reference validation (in a .agent/ directory) ──────────────────

def _agent_dir(tmp_path, verifiers_doc=None, manifest_extra=None,
               extra_files=None):
    agent_dir = tmp_path / ".agent"
    agent_dir.mkdir()
    manifest = {
        "aes": "1.5", "name": "test-project", "version": "0.1.0",
        "description": "Test project for verifiers",
        "agent": {"instructions": "instructions.md"},
    }
    manifest.update(manifest_extra or {})
    (agent_dir / "agent.yaml").write_text(yaml.dump(manifest))
    (agent_dir / "instructions.md").write_text("# Test")
    if verifiers_doc is not None:
        (agent_dir / "verifiers").mkdir()
        (agent_dir / "verifiers" / "verifiers.yaml").write_text(yaml.dump(verifiers_doc))
    for rel, content in (extra_files or {}).items():
        p = agent_dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
    return agent_dir


def _errors(results):
    return [m for r in results if not r.valid for m in r.errors]


def _warnings(results):
    return [m for r in results if r.valid for m in r.errors if "(warning)" in m]


class TestVerifiersCrossRefs:
    def test_clean_project_no_errors(self, tmp_path):
        doc = {
            "apiVersion": "aes/v1", "kind": "Verifiers",
            "verifiers": [
                {"id": "audit", "check": {"kind": "llm", "prompt": "Audit"}},
                {"id": "metrics", "check": {"kind": "script",
                    "command": "python .agent/verifiers/check.py", "pass_when": "exit_zero"}},
                {"id": "ready", "check": {"kind": "composite", "mode": "sequence",
                    "verifiers": ["audit", "metrics"]}},
            ],
            "gates": [{"verifier": "metrics", "on_tool": "Bash: git push*"}],
        }
        agent_dir = _agent_dir(tmp_path, doc,
                               extra_files={"verifiers/check.py": "#!/usr/bin/env python\n"})
        results = validate_agent_dir(agent_dir)
        assert not _errors(results), _errors(results)

    def test_unknown_gate_verifier_is_error(self, tmp_path):
        doc = {"apiVersion": "aes/v1", "kind": "Verifiers",
               "verifiers": [{"id": "real", "check": {"kind": "script",
                   "command": "echo ok", "pass_when": "exit_zero"}}],
               "gates": [{"verifier": "ghost", "on_tool": "Edit"}]}
        results = validate_agent_dir(_agent_dir(tmp_path, doc))
        assert any("unknown verifier 'ghost'" in e for e in _errors(results))

    def test_composite_cycle_is_error(self, tmp_path):
        doc = {"apiVersion": "aes/v1", "kind": "Verifiers", "verifiers": [
            {"id": "a", "check": {"kind": "composite", "mode": "all", "verifiers": ["b"]}},
            {"id": "b", "check": {"kind": "composite", "mode": "all", "verifiers": ["a"]}},
        ]}
        results = validate_agent_dir(_agent_dir(tmp_path, doc))
        assert any("circular" in e for e in _errors(results))

    def test_composite_unknown_member_is_error(self, tmp_path):
        doc = {"apiVersion": "aes/v1", "kind": "Verifiers", "verifiers": [
            {"id": "a", "check": {"kind": "composite", "mode": "all", "verifiers": ["ghost"]}},
        ]}
        results = validate_agent_dir(_agent_dir(tmp_path, doc))
        assert any("unknown verifier 'ghost'" in e for e in _errors(results))

    def test_command_gate_unknown_verifier_is_error(self, tmp_path):
        doc = {"apiVersion": "aes/v1", "kind": "Verifiers", "verifiers": []}
        manifest_extra = {"commands": [
            {"id": "train", "path": "commands/train.md",
             "gates": [{"verifier": "ghost", "after_phase": 2}]},
        ]}
        agent_dir = _agent_dir(tmp_path, doc, manifest_extra,
                               extra_files={"commands/train.md": "# /train\n"})
        results = validate_agent_dir(agent_dir)
        assert any("unknown verifier 'ghost'" in e for e in _errors(results))

    def test_missing_script_warns(self, tmp_path):
        doc = {"apiVersion": "aes/v1", "kind": "Verifiers", "verifiers": [
            {"id": "x", "check": {"kind": "script",
                "command": "python .agent/verifiers/nope.py", "pass_when": "exit_zero"}},
        ]}
        results = validate_agent_dir(_agent_dir(tmp_path, doc))
        assert any("nope.py" in w for w in _warnings(results))

    def test_llm_bound_on_tool_warns(self, tmp_path):
        doc = {"apiVersion": "aes/v1", "kind": "Verifiers",
               "verifiers": [{"id": "audit", "check": {"kind": "llm", "prompt": "Audit"}}],
               "gates": [{"verifier": "audit", "on_tool": "Edit"}]}
        results = validate_agent_dir(_agent_dir(tmp_path, doc))
        assert any("cannot be hard-enforced" in w for w in _warnings(results))

    def test_workflow_verify_unknown_is_error(self, tmp_path):
        doc = {"apiVersion": "aes/v1", "kind": "Verifiers",
               "verifiers": [{"id": "known", "check": {"kind": "script",
                   "command": "echo ok", "pass_when": "exit_zero"}}]}
        wf = {"aes_workflow": "1.0", "id": "wf", "entity": "thing",
              "states": {"a": {"initial": True}, "b": {"terminal": True}},
              "transitions": [{"from": "a", "to": "b", "verify": "ghost"}]}
        agent_dir = _agent_dir(tmp_path, doc,
                               manifest_extra={"workflows": [{"path": "workflows/wf.yaml"}]},
                               extra_files={"workflows/wf.yaml": yaml.dump(wf)})
        results = validate_agent_dir(agent_dir)
        assert any("transition verify references unknown verifier 'ghost'" in e
                   for e in _errors(results))


# ── Sync compilation (gate → hook + markdown) ────────────────────────────

def _sync_project(tmp_path):
    """A minimal valid project whose composite gate binds on the publish tool."""
    project = tmp_path / "project"
    agent_dir = project / ".agent"
    agent_dir.mkdir(parents=True)
    (agent_dir / "agent.yaml").write_text(yaml.dump({
        "aes": "1.5", "name": "verif-demo", "version": "0.1.0",
        "description": "Verifier sync demo",
        "agent": {"instructions": "instructions.md"},
    }))
    (agent_dir / "instructions.md").write_text("# Demo")
    (agent_dir / "verifiers").mkdir()
    (agent_dir / "verifiers" / "verifiers.yaml").write_text(yaml.dump({
        "apiVersion": "aes/v1", "kind": "Verifiers",
        "verifiers": [
            {"id": "rules-followed", "check": {"kind": "llm", "auditor": "subagent",
                "prompt": "Audit the changes.", "rules": ["security"]}},
            {"id": "metrics-beat-baseline", "check": {"kind": "script",
                "command": "python .agent/verifiers/check_metrics.py",
                "pass_when": "exit_zero"}},
            {"id": "publish-ready", "check": {"kind": "composite", "mode": "sequence",
                "verifiers": ["rules-followed", "metrics-beat-baseline"]}},
        ],
        "gates": [{"verifier": "publish-ready",
                   "on_tool": "Bash: python run.py --stage publish*"}],
    }))
    (agent_dir / "verifiers" / "check_metrics.py").write_text("#!/usr/bin/env python\n")
    return project


class TestVerifiersSync:
    def test_claude_gate_compiles_to_blocking_hook(self, tmp_path):
        project = _sync_project(tmp_path)
        result = CliRunner().invoke(cli, ["sync", str(project), "-t", "claude"])
        assert result.exit_code == 0, result.output

        hooks = json.loads((project / ".claude" / "hooks.json").read_text())
        pre = [h for h in hooks["hooks"] if h["event"] == "PreToolUse"]
        assert len(pre) == 1
        entry = pre[0]
        assert entry["toolNames"] == ["Bash"]
        assert "check_metrics.py" in entry["command"]
        assert "--gate metrics-beat-baseline" in entry["command"]

    def test_claude_md_has_audit_but_not_script_line(self, tmp_path):
        project = _sync_project(tmp_path)
        CliRunner().invoke(cli, ["sync", str(project), "-t", "claude"])
        md = (project / "CLAUDE.md").read_text()
        assert "## Verification Gates" in md
        # llm audit is instruction-layer and present
        assert "rules-followed" in md
        # script+on_tool is enforced by the hook, so NOT duplicated as an instruction
        assert "check_metrics.py" not in md

    def test_codex_md_has_both_leaves_no_hooks(self, tmp_path):
        project = _sync_project(tmp_path)
        result = CliRunner().invoke(cli, ["sync", str(project), "-t", "codex"])
        assert result.exit_code == 0, result.output
        md = (project / "AGENTS.md").read_text()
        assert "## Verification Gates" in md
        assert "rules-followed" in md
        # Codex has no hooks, so the script check is rendered as an instruction
        assert "check_metrics.py" in md
        assert not (project / ".claude" / "hooks.json").exists()
