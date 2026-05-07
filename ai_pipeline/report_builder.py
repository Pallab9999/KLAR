"""Mirror Report generation via Claude."""

import json
import logging
import re
from typing import Any, Dict

import anthropic
from app.config import settings

logger = logging.getLogger(__name__)

REPORT_PROMPT = """Generate a Mirror Report for {org_name} ({employee_count} employees).

Process graph: {process_graph_json}
Bottlenecks: {bottlenecks_json}
Interviews completed: {n_interviews}
Signals processed: {n_signals}

Write:
1. executive_summary (3 paragraphs: current state, top 3 bottlenecks with costs, recommended priorities)
2. For each bottleneck: concrete suggested_actions (2-4 items, specific and implementable)
3. Overall confidence assessment

Be direct and specific. Name processes and roles. No generic consulting language.

Return JSON:
{{"executive_summary": "...", "bottleneck_details": [{{"title": "...", "severity": "...", "annual_cost_eur": 0, "suggested_actions": ["..."]}}], "overall_confidence": 0.0, "key_metrics": {{"total_annual_cost_eur": 0, "avg_delay_days": 0, "critical_count": 0}}}}"""


async def build_mirror_report(org_name: str, employee_count: int, process_graph: Dict, bottlenecks: list, n_interviews: int, n_signals: int) -> Dict[str, Any]:
    client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
    prompt = REPORT_PROMPT.format(org_name=org_name, employee_count=employee_count, process_graph_json=json.dumps(process_graph, default=str)[:10000], bottlenecks_json=json.dumps(bottlenecks, default=str)[:5000], n_interviews=n_interviews, n_signals=n_signals)
    try:
        response = await client.messages.create(model="claude-sonnet-4-20250514", max_tokens=4096, messages=[{"role": "user", "content": prompt}], temperature=0.2)
        content = response.content[0].text
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            match = re.search(r"```json?\s*([\s\S]*?)\s*```", content)
            if match:
                return json.loads(match.group(1))
            return {"executive_summary": content, "bottleneck_details": [], "overall_confidence": 0.5}
    except Exception as e:
        logger.error(f"Report generation failed: {e}")
        return {"executive_summary": "Report generation failed. Please retry.", "bottleneck_details": [], "overall_confidence": 0.0}
