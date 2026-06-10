"""
AlertBrain — AI action-item extraction from meetings, ERP alerts & logs.

Engine priority (first available key wins):
  1. NVIDIA NIM  — meta/llama-3.1-70b-instruct via OpenAI-compatible API
                   (free tier: 5,000 credits at build.nvidia.com)
  2. Anthropic   — Claude Opus 4.8 via Anthropic SDK
  3. Local NLP   — fully offline rule-based extractor (always works)

Set keys in backend/.env:
  NVIDIA_API_KEY=nvapi-...
  ANTHROPIC_API_KEY=sk-ant-...   (optional secondary)
"""
from __future__ import annotations

import json
import os
import re
from datetime import date, timedelta

# NVIDIA NIM
NVIDIA_MODEL = "meta/llama-3.1-70b-instruct"
NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"

# Anthropic fallback
CLAUDE_MODEL = "claude-opus-4-8"

SYSTEM_PROMPT = (
    "You are AlertBrain, an operations analyst for an automotive OEM supply-chain "
    "control tower. Extract concrete, assignable action items from the input "
    "(meeting notes, ERP alerts, or logs). Return ONLY valid JSON — no markdown fences, "
    "no commentary — matching this exact schema:\n"
    '{"summary": "string", "action_items": [{"task": "string", "owner": "string or null", '
    '"due_date": "ISO date string or null", "priority": "Critical|High|Medium|Low", '
    '"category": "Sourcing|Quality|Production|Logistics|Finance|Other", '
    '"linked_entity": "string or null"}], '
    '"risks_flagged": ["string"], "sentiment": "positive|neutral|negative"}\n'
    "Rules: infer priority from urgency language; do not invent owners not present in the text; "
    "linked_entity = supplier/part name or ID if mentioned."
)


# ---------------------------------------------------------------------------
# Key helpers
# ---------------------------------------------------------------------------

def _nvidia_key() -> str:
    return os.getenv("NVIDIA_API_KEY", "")

def _anthropic_key() -> str:
    return os.getenv("ANTHROPIC_API_KEY", "")

def _active_engine() -> str:
    if _nvidia_key():
        return "nvidia"
    if _anthropic_key():
        return "anthropic"
    return "local"


# ---------------------------------------------------------------------------
# NVIDIA NIM path (primary)
# ---------------------------------------------------------------------------

def extract_with_nvidia(text: str) -> dict | None:
    if not _nvidia_key():
        return None
    try:
        from openai import OpenAI
        client = OpenAI(api_key=_nvidia_key(), base_url=NVIDIA_BASE_URL)
        resp = client.chat.completions.create(
            model=NVIDIA_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
            max_tokens=1500,
            temperature=0.2,
        )
        raw = resp.choices[0].message.content or ""
        raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
        data = json.loads(raw)
        data["_engine"] = f"NVIDIA NIM ({NVIDIA_MODEL})"
        return data
    except Exception as e:
        print(f"[AlertBrain] NVIDIA path failed, trying fallback: {e}")
        return None


# ---------------------------------------------------------------------------
# Anthropic Claude path (secondary)
# ---------------------------------------------------------------------------

def extract_with_claude(text: str) -> dict | None:
    if not _anthropic_key():
        return None
    try:
        from anthropic import Anthropic
        client = Anthropic()
        msg = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=1500,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": text}],
        )
        raw = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
        raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
        data = json.loads(raw)
        data["_engine"] = f"Claude ({CLAUDE_MODEL})"
        return data
    except Exception as e:
        print(f"[AlertBrain] Claude path failed, using local fallback: {e}")
        return None


# ---------------------------------------------------------------------------
# Local rule-based fallback NLP
# ---------------------------------------------------------------------------

PRIORITY_CUES = {
    "Critical": ["urgent", "immediately", "asap", "critical", "halt", "stop ship",
                 "line down", "recall", "escalate", "emergency"],
    "High": ["high priority", "by eod", "by end of day", "today", "blocker",
             "shortage", "delay", "overdue", "risk"],
    "Medium": ["soon", "this week", "follow up", "review", "monitor"],
}
CATEGORY_CUES = {
    "Sourcing": ["supplier", "sourcing", "vendor", "procure", "alternate", "po ", "purchase"],
    "Quality": ["defect", "quality", "cpk", "ppm", "inspection", "scrap", "rework", "ncr"],
    "Production": ["production", "line", "shift", "throughput", "oee", "downtime", "machine"],
    "Logistics": ["shipment", "freight", "logistics", "port", "transit", "customs", "lead time"],
    "Finance": ["cost", "price", "budget", "payment", "invoice", "credit", "spend"],
}
OWNER_RE = re.compile(r"@(\w+)|\b([A-Z][a-z]+)\s+(?:will|to|should|owns?|is responsible)")
ACTION_VERBS = ["follow up", "contact", "review", "order", "qualify", "audit", "escalate",
                "investigate", "approve", "ship", "schedule", "update", "confirm", "raise",
                "negotiate", "switch", "inspect", "monitor", "prepare", "send", "check"]


def _classify(line: str, cues: dict, default: str) -> str:
    low = line.lower()
    for label, words in cues.items():
        if any(w in low for w in words):
            return label
    return default


def _due_date(line: str) -> str | None:
    low = line.lower()
    today = date.today()
    if "today" in low or "eod" in low or "asap" in low or "immediately" in low:
        return today.isoformat()
    if "tomorrow" in low:
        return (today + timedelta(days=1)).isoformat()
    if "this week" in low or "by friday" in low:
        return (today + timedelta(days=(4 - today.weekday()) % 7 or 7)).isoformat()
    if "next week" in low:
        return (today + timedelta(days=7)).isoformat()
    m = re.search(r"by (\d{1,2})[/-](\d{1,2})", low)
    if m:
        try:
            return date(today.year, int(m.group(2)), int(m.group(1))).isoformat()
        except Exception:
            return None
    return None


def _owner(line: str) -> str | None:
    m = OWNER_RE.search(line)
    if m:
        return m.group(1) or m.group(2)
    return None


def _linked_entity(line: str) -> str | None:
    m = re.search(r"\b(SUP-\d{3}|PRT-\d{3})\b", line)
    if m:
        return m.group(1)
    m = re.search(r"\b([A-Z][A-Za-z]+(?:\s[A-Z][A-Za-z]+){0,2})\b", line)
    return m.group(1) if m else None


def extract_local(text: str) -> dict:
    lines = re.split(r"[\n\r]+|(?<=[.!?])\s+", text)
    items = []
    risks = []
    neg_words = ["delay", "shortage", "risk", "fail", "down", "defect", "overdue", "stuck"]
    pos_words = ["resolved", "on track", "ahead", "approved", "improved", "good", "ready"]
    neg = pos = 0
    for raw in lines:
        line = raw.strip(" -•*\t")
        if len(line) < 6:
            continue
        low = line.lower()
        neg += sum(low.count(w) for w in neg_words)
        pos += sum(low.count(w) for w in pos_words)
        is_action = any(v in low for v in ACTION_VERBS) or low.startswith(("action", "todo", "ai:"))
        if "risk" in low or "shortage" in low or "delay" in low:
            risks.append(line[:160])
        if not is_action:
            continue
        items.append({
            "task": line[:200],
            "owner": _owner(line),
            "due_date": _due_date(line),
            "priority": _classify(line, PRIORITY_CUES, "Medium"),
            "category": _classify(line, CATEGORY_CUES, "Other"),
            "linked_entity": _linked_entity(line),
        })
    sentiment = "negative" if neg > pos + 1 else "positive" if pos > neg + 1 else "neutral"
    summary = (f"Extracted {len(items)} action item(s) and {len(set(risks))} risk flag(s). "
               f"Overall tone: {sentiment}.")
    return {
        "summary": summary,
        "action_items": items,
        "risks_flagged": list(dict.fromkeys(risks))[:8],
        "sentiment": sentiment,
        "_engine": "Local rule-based NLP (offline)",
    }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def extract(text: str) -> dict:
    result = extract_with_nvidia(text) or extract_with_claude(text) or extract_local(text)
    result.setdefault("action_items", [])
    result.setdefault("risks_flagged", [])
    result.setdefault("sentiment", "neutral")
    result["item_count"] = len(result["action_items"])
    result["nvidia_enabled"] = bool(_nvidia_key())
    result["claude_enabled"] = bool(_anthropic_key())
    result["active_engine"] = _active_engine()
    return result


def _have_key() -> bool:
    """Legacy helper — returns True if ANY LLM key is configured."""
    return bool(_nvidia_key() or _anthropic_key())


SAMPLE_TRANSCRIPT = """Supply Chain War-Room — Daily Standup

- CRITICAL: Line 3 is down due to EV Battery Module (PRT-001) shortage. CATL shipment delayed at port. Priya will escalate to logistics immediately.
- Semiconductor MCU lead times from Taiwan up 40% this week — high risk of disruption. Rahul to qualify the alternate 28nm MCU supplier by Friday.
- Quality: Brake Caliper defect PPM trending up, Cpk dropped to 1.12. Anand to schedule an inspection audit this week.
- Rare-earth magnet pricing jumped 22%. Finance flagged budget risk. Meera to review LFP/ferrite substitution costs next week.
- Good news: Wiring Harness reorder approved, on track for next batch.
- Action: contact Sona Comstar (SUP-004) to confirm spare capacity for traction motors.
"""
