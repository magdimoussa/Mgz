"""Ad Director web app.

    pip install -r requirements.txt
    APP_PASSWORD=... ANTHROPIC_API_KEY=... uvicorn app.server:app --port 8000

Run from the ad-director folder. Everything is behind HTTP Basic auth when APP_PASSWORD is
set — and it must be set anywhere but your own laptop: one run is ~1M tokens.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import runner

ROOT = runner.ROOT
STATIC = Path(__file__).resolve().parent / "static"
BRAND = ROOT / "brand-memory"
BRIEFS = ROOT / "briefs"
runner.RUNS.mkdir(exist_ok=True)

PASSWORD = os.environ.get("APP_PASSWORD", "")
USER = os.environ.get("APP_USER", "skew")
DEFAULT_MODEL = os.environ.get("AD_DIRECTOR_MODEL") or None   # None = Claude Code default
DEFAULT_BUDGET = float(os.environ.get("AD_DIRECTOR_BUDGET_USD", "40"))
MAX_CONCURRENT = int(os.environ.get("AD_DIRECTOR_MAX_CONCURRENT", "2"))

security = HTTPBasic(auto_error=False)


def auth(creds: HTTPBasicCredentials | None = Depends(security)) -> None:
    if not PASSWORD:
        return
    ok = creds is not None and secrets.compare_digest(creds.username, USER) and \
        secrets.compare_digest(creds.password, PASSWORD)
    if not ok:
        raise HTTPException(401, "Sign in", headers={"WWW-Authenticate": "Basic"})


app = FastAPI(title="Ad Director", dependencies=[Depends(auth)])
app.mount("/static", StaticFiles(directory=STATIC), name="static")
TASKS: dict[str, asyncio.Task] = {}

SLUG = re.compile(r"[^a-z0-9]+")


def slugify(s: str) -> str:
    return SLUG.sub("-", s.lower()).strip("-")[:40] or "client"


def safe_run(run_id: str) -> str:
    if not re.fullmatch(r"[a-z0-9-]{3,80}", run_id) or not runner.run_dir(run_id).exists():
        raise HTTPException(404, "No such run")
    return run_id


# ---------------------------------------------------------------- models

class Competitor(BaseModel):
    competitor: str = ""
    features: str = ""
    source: str = ""


class Channel(BaseModel):
    platform: str = ""
    format: str = ""
    duration: int = 30
    aspect: str = ""


class BriefIn(BaseModel):
    client: str
    raw_brief: str = ""
    market: str = "EG"
    language: str = ""
    air_date: str = ""
    category: str = ""
    business_problem: str = ""
    role_of_comms: str = ""
    budget_band: str = ""
    distinctive_assets: list[str] = Field(default_factory=list)
    competitors: list[Competitor] = Field(default_factory=list)
    channels: list[Channel] = Field(default_factory=list)
    mandatories: str = ""
    primary_metric: str = ""
    brand_memory: str | None = None     # full markdown; saved to brand-memory/<slug>.md
    demo: bool = False
    budget_usd: float | None = None
    model: str | None = None


# ---------------------------------------------------------------- checks

def calendar(air_date: str, market: str) -> str:
    if not air_date:
        return ""
    try:
        dt.date.fromisoformat(air_date)
    except ValueError:
        return "Air date is not a valid YYYY-MM-DD date."
    r = subprocess.run([sys.executable, "scripts/calendar.py", air_date, market],
                       cwd=ROOT, capture_output=True, text=True, timeout=30)
    return (r.stdout or r.stderr).strip()


def preflight(b: BriefIn) -> list[dict]:
    """The same blocking rules the parse pass enforces, checked before money is spent."""
    issues = []
    bp = b.business_problem.strip().lower()
    if not bp:
        issues.append({"level": "block", "field": "business_problem",
                       "text": "No business problem. What is going wrong commercially, and what happens if it isn't fixed?"})
    elif len(bp) < 40 or re.match(r"^(raise|build|increase|drive|grow) (brand )?(awareness|consideration|love)", bp):
        issues.append({"level": "block", "field": "business_problem",
                       "text": "This reads like an objective, not a problem. Say what is going wrong commercially."})
    assets = [a for a in b.distinctive_assets if a.strip()]
    if not assets:
        issues.append({"level": "block", "field": "distinctive_assets",
                       "text": "No distinctive assets. Every idea will fail the brand-swap test."})
    elif len(assets) < 3:
        issues.append({"level": "warn", "field": "distinctive_assets",
                       "text": "Thin distinctive assets (beyond logo and colour?). Expect brand-swap rejections."})
    comps = [c for c in b.competitors if c.competitor.strip()]
    if not comps:
        issues.append({"level": "block", "field": "competitor_features",
                       "text": "No competitor features. The smoke test died here — the adversary will kill parity claims."})
    for c in comps:
        if not re.search(r"https?://|\.pdf|report|statement", c.source, re.I):
            issues.append({"level": "block", "field": "competitor_features",
                           "text": f"{c.competitor}: needs a source (URL or document). 'Known in market' is not a source."})
    if not [c for c in b.channels if c.platform.strip()]:
        issues.append({"level": "warn", "field": "channels",
                       "text": "No channels. They must be decided before generation; the agent will infer them."})
    if not b.air_date:
        issues.append({"level": "warn", "field": "air_date", "text": "No air date — lead time can't be checked."})
    return issues


def compose_brief(b: BriefIn) -> str:
    lines = [f"# Brief — {b.client}", "", "*Submitted through the Ad Director intake form "
             f"on {dt.date.today().isoformat()}.*", ""]
    if b.raw_brief.strip():
        lines += ["## As the client sent it", "", b.raw_brief.strip(), ""]
    lines += ["## Structured fields from the intake form", ""]
    kv = [("Brand", b.client), ("Market", b.market), ("Language", b.language),
          ("Category", b.category), ("Air date", b.air_date), ("Role of comms", b.role_of_comms),
          ("Budget band", b.budget_band), ("Primary metric", b.primary_metric)]
    lines += [f"- **{k}:** {v}" for k, v in kv if v]
    lines += ["", "### Business problem", "", b.business_problem.strip() or "_NOT SUPPLIED_", ""]
    lines += ["### Distinctive assets", ""]
    lines += [f"- {a}" for a in b.distinctive_assets if a.strip()] or ["_NOT SUPPLIED_"]
    lines += ["", "### Competitor features (with sources)", ""]
    comps = [c for c in b.competitors if c.competitor.strip()]
    lines += [f"- **{c.competitor}** — {c.features} — source: {c.source or '_NONE_'}" for c in comps] or ["_NOT SUPPLIED_"]
    lines += ["", "### Channels (decided before generation)", ""]
    chans = [c for c in b.channels if c.platform.strip()]
    lines += [f"- {c.platform} · {c.format} · {c.duration}s{' · ' + c.aspect if c.aspect else ''}" for c in chans] \
        or ["_NOT SUPPLIED — infer and flag_"]
    if b.mandatories.strip():
        lines += ["", "### Mandatories", "", b.mandatories.strip()]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- routes

@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


def auth_mode() -> str | None:
    """API key if set; otherwise the local Claude Code sign-in (fine on your own machine)."""
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("CLAUDE_CODE_OAUTH_TOKEN"):
        return "api_key"
    if os.environ.get("AD_DIRECTOR_USE_CLAUDE_LOGIN") == "1":
        return "claude_login"
    return None


@app.get("/api/config")
def config():
    return {"auth": bool(PASSWORD), "default_budget": DEFAULT_BUDGET, "model": DEFAULT_MODEL,
            "live": auth_mode() is not None, "auth_mode": auth_mode(),
            "passes": [{"key": k, "label": l} for k, l, _ in runner.PASSES]}


@app.get("/api/brand-memory")
def brand_list():
    return [{"slug": p.stem, "has_assets": "## Distinctive assets" in p.read_text()}
            for p in sorted(BRAND.glob("*.md")) if p.name != "_template.md"]


@app.get("/api/brand-memory/{slug}", response_class=PlainTextResponse)
def brand_get(slug: str):
    p = BRAND / f"{slugify(slug)}.md"
    return p.read_text() if p.exists() else (BRAND / "_template.md").read_text().replace(
        "# <Client name>", f"# {slug}")


@app.get("/api/example")
def example():
    return {"client": "Wafra", "raw_brief": (BRIEFS / "example-brief.md").read_text().split("---")[1].strip(),
            "market": "EG", "language": "egyptian", "air_date": "2027-02-15", "category": "Savings fintech",
            "budget_band": "mid"}


@app.post("/api/check")
def check(b: BriefIn):
    return {"issues": preflight(b), "calendar": calendar(b.air_date, b.market), "brief_md": compose_brief(b)}


@app.post("/api/runs")
async def create_run(b: BriefIn):
    active = [t for t in TASKS.values() if not t.done()]
    if len(active) >= MAX_CONCURRENT:
        raise HTTPException(429, f"{len(active)} runs already in progress. Wait for one to finish.")
    if not b.demo and not config()["live"]:
        raise HTTPException(400, "No credentials: set ANTHROPIC_API_KEY, or on your own machine start with ./run-local.sh (uses your Claude Code login).")

    slug = slugify(b.client)
    run_id = f"{slug}-{dt.datetime.now().strftime('%Y%m%d-%H%M%S')}"
    runner.run_dir(run_id).mkdir(parents=True)
    runner.out_dir(run_id).mkdir(parents=True)

    if b.brand_memory and b.brand_memory.strip() and not b.demo:
        (BRAND / f"{slug}.md").write_text(b.brand_memory)
    brief_rel = f"briefs/{run_id}.md"
    (ROOT / brief_rel).write_text(compose_brief(b))

    budget = b.budget_usd or DEFAULT_BUDGET
    runner.write_meta(run_id, {"id": run_id, "client": b.client, "market": b.market,
                               "air_date": b.air_date, "status": "queued", "demo": b.demo,
                               "budget_usd": budget, "brief": brief_rel,
                               "created": runner._now(), "issues": preflight(b)})
    coro = runner.run_demo(run_id) if b.demo else runner.run_pipeline(
        run_id, brief_rel, model=b.model or DEFAULT_MODEL, budget_usd=budget)
    TASKS[run_id] = asyncio.create_task(coro)
    return {"id": run_id}


@app.get("/api/runs")
def list_runs():
    out = []
    for d in sorted(runner.RUNS.glob("*"), key=lambda p: p.stat().st_mtime, reverse=True):
        m = runner.read_meta(d.name)
        if m:
            out.append({k: m.get(k) for k in ("id", "client", "market", "status", "outcome",
                                              "created", "cost_usd", "demo")})
    return out


def _status_alive(run_id: str, meta: dict) -> dict:
    # a server restart orphans a "running" run; say so instead of spinning forever
    if meta.get("status") in ("running", "queued") and run_id not in TASKS:
        meta = runner.update_meta(run_id, status="interrupted")
    return meta


@app.get("/api/runs/{run_id}")
def get_run(run_id: str, since: int = 0):
    run_id = safe_run(run_id)
    meta = _status_alive(run_id, runner.read_meta(run_id))
    d = runner.out_dir(run_id)
    files = sorted(p.name for p in d.glob("*") if p.is_file()) if d.exists() else []
    return {"meta": meta, "passes": runner.pass_status(run_id), "files": files,
            "summary": runner.summary(run_id), "events": runner.read_events(run_id, since),
            "event_count": since + len(runner.read_events(run_id, since))}


@app.get("/api/runs/{run_id}/files/{name}", response_class=PlainTextResponse)
def get_file(run_id: str, name: str):
    run_id = safe_run(run_id)
    if "/" in name or name.startswith("."):
        raise HTTPException(400, "Bad name")
    p = runner.out_dir(run_id) / name
    if not p.exists():
        raise HTTPException(404, "No such file")
    return p.read_text(encoding="utf-8", errors="replace")


@app.get("/api/runs/{run_id}/brief", response_class=PlainTextResponse)
def get_brief(run_id: str):
    run_id = safe_run(run_id)
    return (ROOT / runner.read_meta(run_id)["brief"]).read_text()


@app.post("/api/runs/{run_id}/cancel")
def cancel(run_id: str):
    run_id = safe_run(run_id)
    t = TASKS.get(run_id)
    if t and not t.done():
        t.cancel()
        return {"ok": True}
    return JSONResponse({"ok": False, "detail": "Not running"}, status_code=409)
