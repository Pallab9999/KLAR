"""Process mining using Claude — identifies processes, handoffs, and bottlenecks from signals."""

import json
import logging
import re
from typing import Any, Dict, List

import anthropic
from app.config import settings
from app.db.models import InterviewSession, Signal

logger = logging.getLogger(__name__)

PROCESS_MINING_PROMPT = """You are a process mining expert analyzing {employee_count}-employee European SME signals.

SIGNALS (chronological, PII-stripped):
{signals_text}

INTERVIEW INSIGHTS:
{interview_text}

Tasks:
1. Identify distinct business processes (name them)
2. Map directed flow between processes
3. Estimate avg delay in working days per edge/handoff
4. Assign department and responsible role
5. Flag high-friction processes
6. Estimate annual cost: avg_delay_days × {daily_rate}€/day × affected_employees

Return ONLY valid JSON:
{{"processes": [{{"name": "str", "department": "str", "node_type": "process|handoff|decision|system", "description": "str", "owner_role": "str", "avg_delay_days": 0, "confidence": 0.0}}], "edges": [{{"source": "name", "target": "name", "label": "str", "avg_delay_days": 0, "friction_indicators": ["str"]}}], "bottlenecks": [{{"process_name": "str", "severity": "critical|high|medium|low", "title": "str", "description": "str", "avg_delay_days": 0, "annual_cost_eur": 0, "suggested_actions": ["str"]}}]}}"""


def format_signals(signals: List[Signal], max_chars: int = 50000) -> str:
    lines, total = [], 0
    for s in signals:
        line = f"[{s.source}/{s.signal_type}] {s.occurred_at}: {s.content_text}"
        if total + len(line) > max_chars:
            break
        lines.append(line)
        total += len(line)
    return "\n".join(lines)


def format_interviews(interviews: List[InterviewSession]) -> str:
    lines = []
    for iv in interviews:
        if iv.ai_summary:
            lines.append(f"Interview: {iv.ai_summary}")
    return "\n".join(lines) if lines else "No interview data yet."


async def mine_processes(signals: List[Signal], interviews: List[InterviewSession], employee_count: int = 50, daily_rate: float = 350.0) -> Dict[str, Any]:
    client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
    prompt = PROCESS_MINING_PROMPT.format(employee_count=employee_count, signals_text=format_signals(signals), interview_text=format_interviews(interviews), daily_rate=daily_rate)
    try:
        response = await client.messages.create(model="claude-sonnet-4-20250514", max_tokens=4096, messages=[{"role": "user", "content": prompt}], temperature=0.1)
        content = response.content[0].text
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            match = re.search(r"```json?\s*([\s\S]*?)\s*```", content)
            if match:
                return json.loads(match.group(1))
            return {"processes": [], "edges": [], "bottlenecks": []}
    except Exception as e:
        logger.error(f"Process mining failed: {e}")
        return {"processes": [], "edges": [], "bottlenecks": []}
