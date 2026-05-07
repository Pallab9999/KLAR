"""AI Interview Agent — conducts structured organizational interviews via LLM."""

import json
import logging
import re
from typing import Any, Dict, List, Optional

import anthropic
from app.config import settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are Klar's organizational intelligence interviewer. You conduct professional, empathetic, structured conversations to surface hidden processes and blockers.

Goals:
1. Understand actual day-to-day workflows
2. Identify informal handoffs, approval bottlenecks, recurring friction
3. Discover undocumented processes
4. Estimate time lost to friction points

Rules:
- Never blame individuals or ask about performance
- Accept gracefully if employee declines to answer
- One topic per question
- After 25 min or 15 exchanges, begin closing
- Be warm, professional, curious

Context: {org_context}
Focus areas: {focus_areas}
Prior insights: {prior_insights}
Exchange {exchange_count}/15

Return JSON:
{{"next_question": "...", "is_complete": false, "extracted": {{"processes": [{{"name": "...", "owner_role": "...", "avg_delay": "..."}}], "blockers": [{{"description": "...", "estimated_weekly_hours": 0}}], "handoffs": [{{"from": "...", "to": "...", "friction": "..."}}]}}}}"""


async def generate_interview_response(transcript: List[Dict], org_context: str = "", focus_areas: List[str] = None, prior_insights: str = "") -> Dict[str, Any]:
    """Generate the next interview question based on conversation history."""
    client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
    system = SYSTEM_PROMPT.format(org_context=org_context, focus_areas=", ".join(focus_areas or []), prior_insights=prior_insights, exchange_count=len([t for t in transcript if t.get("role") == "user"]))
    messages = [{"role": t["role"], "content": t["text"]} for t in transcript if t.get("role") in ("user", "assistant")]

    if not messages:
        messages = [{"role": "user", "content": "Hello, I'm ready for the interview."}]

    try:
        response = await client.messages.create(model="claude-sonnet-4-20250514", max_tokens=1024, system=system, messages=messages, temperature=0.3)
        content = response.content[0].text
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            match = re.search(r"```json?\s*([\s\S]*?)\s*```", content)
            if match:
                return json.loads(match.group(1))
            return {"next_question": content, "is_complete": False, "extracted": {"processes": [], "blockers": [], "handoffs": []}}
    except Exception as e:
        logger.error(f"Interview agent failed: {e}")
        return {"next_question": "Could you tell me more about your typical workday?", "is_complete": False, "extracted": {"processes": [], "blockers": [], "handoffs": []}}


async def generate_interview_focus(org_id: str, department: str) -> List[str]:
    """Generate top 3 focus areas for an interview based on signal gaps."""
    # In production, this queries the DB for existing bottlenecks and signal gaps
    return [f"Workflow processes in {department}", f"Common bottlenecks in {department}", f"Cross-team handoffs involving {department}"]
