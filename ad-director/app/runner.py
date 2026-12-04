"""Runs one brief through the make-ad pipeline, unattended, via the Claude Agent SDK.

The pipeline itself is unchanged: the Agent SDK loads this project's CLAUDE.md, the
make-ad skill and the five subagents exactly as Claude Code does. This module only adds
what an unattended run needs: a fixed output folder, a rule for every place the skill
says "ask the user", a spend cap, and a progress log the UI can read.
"""
from __future__ import annotations

import asyncio
import json
import re
import shutil
import time
import traceback
from dataclasses import asdict, is_dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"
OUTPUT = ROOT / "output"
SMOKETEST = OUTPUT / "smoketest-2026-12-04"

# Which file marks which pass as reached. Order matters.
PASSES = [
    ("setup", "Set up", []),
    ("parse", "Parse", ["01-brief.json", "00-blocked.md"]),
    ("insight", "Insight", ["02-insights.md"]),
    ("generate", "Generate", ["03-candidates-A.md", "03-candidates-B.md", "03-candidates-C.md", "03-candidates.md"]),
    ("critique", "Critique", ["04-scorecard.md"]),
    ("adversary", "Adversary", ["05-idea.md", "05-adversary.md"]),
    ("develop", "Develop", ["06-script.md", "07-shotlist.md", "08-boards.md"]),
]

ALLOWED_TOOLS = [
    "Read", "Write", "Edit", "Glob", "Grep", "WebSearch", "WebFetch",
    "Task", "Agent", "Skill", "TodoWrite",
    "Bash(python3 scripts/calendar.py:*)", "Bash(mkdir:*)", "Bash(ls:*)", "Bash(date:*)",
]

HEADLESS_RULES = """\
# Unattended web run — read this before the skill

You are running inside the Ad Director web app. Nobody is watching this conversation and
nobody will reply to a question. The person who submitted the brief reads only the files.

Run the make-ad pipeline: load `.claude/skills/make-ad/SKILL.md` and follow it, with these
overrides for an unattended run:

1. **Output folder is fixed:** `output/{run_id}/`. Use it instead of `output/<client>-<date>/`.
   It already exists.
2. **Wherever the skill says "ask the user" or "tell the user"**, append it to
   `output/{run_id}/00-notes.md` under a short heading, and carry on — except for rule 3.
3. **Blocking brief problems stop the run.** If `business_problem` is missing or is really an
   objective, or `competitor_features` is missing or unsourced, or `distinctive_assets` is
   empty: write `output/{run_id}/00-blocked.md` containing (a) what is missing and why it
   blocks, (b) the exact questions to send the client, numbered. Then write the summary
   (rule 7) with outcome `blocked` and stop. Do NOT inject test values to keep going.
4. **Tension choice:** pick it yourself. Record the pick and the runners-up in `00-notes.md`.
5. **Lead time TIGHT / NOT FEASIBLE:** record it prominently at the top of `00-notes.md` and
   continue.
6. **Rounds:** at most {max_rounds} generation rounds in total (round two files may be
   suffixed `-D`, `-E`, `-F` or `-r2`). If the critic or adversary still leaves nothing,
   stop with outcome `no_survivor` (critic) or `killed` (adversary). That is a correct result.
7. **Always finish by writing** `output/{run_id}/99-summary.json`, valid JSON:
   `{{"outcome": "developed" | "blocked" | "no_survivor" | "killed" | "error",
     "headline": "one sentence for the person who submitted the brief",
     "idea": "the idea in two sentences, or null",
     "line": "the line (Arabic first if MENA), or null",
     "lead_time": "OK | TIGHT | NOT FEASIBLE | unknown",
     "open_items": ["..."],
     "next_step": "what the person should do now"}}`
8. Brand memory: update `brand-memory/<client>.md` at close-out as the skill says. If the
   file does not exist, create it from `brand-memory/_template.md`.
"""


def _now() -> float:
    return time.time()


def run_dir(run_id: str) -> Path:
    return RUNS / run_id


def out_dir(run_id: str) -> Path:
    return OUTPUT / run_id


def read_meta(run_id: str) -> dict:
    p = run_dir(run_id) / "meta.json"
    return json.loads(p.read_text()) if p.exists() else {}


def write_meta(run_id: str, meta: dict) -> None:
    p = run_dir(run_id) / "meta.json"
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(meta, indent=2, ensure_ascii=False))
    tmp.replace(p)


def update_meta(run_id: str, **kw) -> dict:
    meta = read_meta(run_id)
    meta.update(kw)
    write_meta(run_id, meta)
    return meta


def log_event(run_id: str, kind: str, text: str, **extra) -> None:
    ev = {"t": _now(), "kind": kind, "text": text[:600], **extra}
    with open(run_dir(run_id) / "events.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(ev, ensure_ascii=False) + "\n")


def read_events(run_id: str, since: int = 0) -> list[dict]:
    p = run_dir(run_id) / "events.jsonl"
    if not p.exists():
        return []
    lines = p.read_text(encoding="utf-8").splitlines()
    return [json.loads(l) for l in lines[since:] if l.strip()]


def pass_status(run_id: str) -> list[dict]:
    d = out_dir(run_id)
    files = {p.name for p in d.glob("*")} if d.exists() else set()
    reached = -1
    for i, (_, _, markers) in enumerate(PASSES):
        if i == 0 and d.exists():
            reached = 0
        if any(m in files for m in markers) or (
            # round-two candidate files count as generate
            i == 3 and any(re.match(r"03-candidates", f) for f in files)
        ):
            reached = i
    return [{"key": k, "label": lbl, "reached": i <= reached} for i, (k, lbl, _) in enumerate(PASSES)]


def summary(run_id: str) -> dict | None:
    p = out_dir(run_id) / "99-summary.json"
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"outcome": "error", "headline": "99-summary.json was written but is not valid JSON."}


def _short(obj) -> str:
    if isinstance(obj, dict):
        for k in ("description", "file_path", "path", "pattern", "query", "url", "command", "skill", "subagent_type"):
            if k in obj:
                return f"{obj[k]}"
        return json.dumps(obj, ensure_ascii=False)[:160]
    return str(obj)[:160]


def _rel(p: str) -> str:
    try:
        return str(Path(p).resolve().relative_to(ROOT))
    except Exception:
        return p


async def run_pipeline(run_id: str, brief_rel: str, *, model: str | None, budget_usd: float,
                       max_rounds: int = 2) -> None:
    """Drive one unattended run. Every outcome, including a crash, ends in meta.json."""
    from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, ResultMessage,
                                  SystemMessage, TextBlock, ToolUseBlock, query)

    update_meta(run_id, status="running", started=_now())
    log_event(run_id, "status", "Pipeline started")

    system_append = HEADLESS_RULES.format(run_id=run_id, max_rounds=max_rounds)
    options = ClaudeAgentOptions(
        cwd=str(ROOT),
        setting_sources=["project"],           # loads CLAUDE.md, the skill and the subagents
        system_prompt={"type": "preset", "preset": "claude_code", "append": system_append},
        allowed_tools=ALLOWED_TOOLS,
        permission_mode="dontAsk",             # anything not allowed is denied, never prompted
        max_budget_usd=budget_usd,
        model=model,
        stderr=lambda line: None,
    )
    prompt = f"/make-ad {brief_rel}"
    task_names: dict[str, str] = {}

    try:
        async for msg in query(prompt=prompt, options=options):
            name = type(msg).__name__
            if isinstance(msg, AssistantMessage):
                sub = msg.parent_tool_use_id
                who = task_names.get(sub, "subagent") if sub else "director"
                for b in msg.content:
                    if isinstance(b, ToolUseBlock):
                        if b.name in ("Task", "Agent"):
                            agent = b.input.get("subagent_type", "agent")
                            task_names[b.id] = agent
                            log_event(run_id, "agent", f"{agent}: {b.input.get('description', '')}", who=who)
                        elif b.name in ("Write", "Edit"):
                            log_event(run_id, "file", f"{b.name} {_rel(b.input.get('file_path', ''))}", who=who)
                        elif b.name in ("WebSearch", "WebFetch"):
                            log_event(run_id, "search", _short(b.input), who=who)
                        else:
                            log_event(run_id, "tool", f"{b.name} {_short(b.input)}", who=who)
                    elif isinstance(b, TextBlock) and b.text.strip() and not sub:
                        log_event(run_id, "say", b.text.strip(), who=who)
            elif isinstance(msg, ResultMessage):
                update_meta(run_id, cost_usd=msg.total_cost_usd, turns=msg.num_turns,
                            duration_ms=msg.duration_ms, result_subtype=msg.subtype,
                            result_text=(msg.result or "")[:4000], is_error=msg.is_error)
                log_event(run_id, "status", f"Finished ({msg.subtype})", cost=msg.total_cost_usd)
            elif isinstance(msg, SystemMessage):
                if msg.subtype == "init":
                    log_event(run_id, "status", "Agent session initialised")
            elif name == "TaskNotificationMessage":
                log_event(run_id, "agent", f"subagent {getattr(msg, 'status', '')}: {getattr(msg, 'summary', '') or ''}")
            # running cost estimate isn't exposed mid-run; ResultMessage carries the total
    except asyncio.CancelledError:
        update_meta(run_id, status="cancelled", finished=_now())
        log_event(run_id, "status", "Cancelled by user")
        raise
    except Exception as e:  # noqa: BLE001 — every failure must land in the UI
        update_meta(run_id, status="error", finished=_now(), error=f"{type(e).__name__}: {e}")
        log_event(run_id, "error", f"{type(e).__name__}: {e}")
        (run_dir(run_id) / "traceback.txt").write_text(traceback.format_exc())
        return

    s = summary(run_id)
    meta = read_meta(run_id)
    if meta.get("result_subtype") == "error_max_budget_usd":
        status = "budget"
    elif s is None:
        status = "error" if meta.get("is_error") else "done"
    else:
        status = "done"
    update_meta(run_id, status=status, finished=_now(), outcome=(s or {}).get("outcome"))


async def run_demo(run_id: str) -> None:
    """Replays the 2026-12-04 smoke test into a run folder. Free; for testing the UI."""
    update_meta(run_id, status="running", started=_now(), demo=True)
    d = out_dir(run_id)
    steps = [
        ("status", "DEMO — replaying the 2026-12-04 smoke test. No API calls, no cost.", None),
        ("tool", "Bash python3 scripts/calendar.py 2027-02-15 EG", None),
        ("say", "Lead time for Ramadan: 66 days available, ~120 needed -> TIGHT. Recorded in 00-notes.md.", None),
        ("file", "Write output/…/01-brief.json", "01-brief.json"),
        ("agent", "insight-engine: find 3-5 sourced tensions", None),
        ("search", "World Bank Findex 2025 Egypt savings", None),
        ("file", "Write output/…/02-insights.md", "02-insights.md"),
        ("agent", "idea-generator: Agent A — analogy, consequence, situation, absurd", None),
        ("agent", "idea-generator: Agent B — competition, experiment, inversion, dimension", None),
        ("agent", "idea-generator: Agent C — subtraction, unification, multiplication, dependency", None),
        ("file", "Write output/…/03-candidates-A.md", "03-candidates-A.md"),
        ("file", "Write output/…/03-candidates-B.md", "03-candidates-B.md"),
        ("file", "Write output/…/03-candidates-C.md", "03-candidates-C.md"),
        ("file", "Write output/…/03-candidates.md", "03-candidates.md"),
        ("agent", "critic: score 29 candidates against the rubric", None),
        ("search", "Alex Bank Stop Hiding Start Banking 2024", None),
        ("file", "Write output/…/04-scorecard.md", "04-scorecard.md"),
        ("say", "Critic: 1 survivor of 29. Fewer than two — round two.", None),
        ("agent", "idea-generator: round two, Agent D", None),
        ("file", "Write output/…/03-candidates-D.md", "03-candidates-D.md"),
        ("agent", "adversary: attack the survivor", None),
        ("search", "competitor Key Fact Statement savings Egypt", None),
        ("file", "Write output/…/05-adversary.md", "05-adversary.md"),
        ("say", "Adversary: KILLED — every support point appears in a competitor's published KFS.", None),
    ]
    try:
        for kind, text, fname in steps:
            await asyncio.sleep(1.2)
            if fname:
                shutil.copy(SMOKETEST / fname, d / fname)
            log_event(run_id, kind, text, who="director")
        (d / "00-notes.md").write_text(
            "# Notes for you\n\n## Lead time: TIGHT\n\nRamadan 1448 starts 2027-02-08. "
            "66 days available against ~120 needed. This is a smaller brief than the client thinks.\n\n"
            "## Smoke-test findings\n\n" + (SMOKETEST / "00-findings.md").read_text(), encoding="utf-8")
        (d / "99-summary.json").write_text(json.dumps({
            "outcome": "killed",
            "headline": "The critic rejected 28 of 29 candidates and the adversary killed the survivor: "
                        "every support point is category parity.",
            "idea": None, "line": None, "lead_time": "TIGHT",
            "open_items": ["Get a real business_problem from the client",
                           "List competitor features WITH sources",
                           "Find a support point that is actually proprietary"],
            "next_step": "Go back to the client with the questions in 00-notes.md, then re-run.",
        }, indent=2, ensure_ascii=False))
        log_event(run_id, "status", "Finished (demo)")
        update_meta(run_id, status="done", finished=_now(), outcome="killed", cost_usd=0.0)
    except asyncio.CancelledError:
        update_meta(run_id, status="cancelled", finished=_now())
        raise
