"""Database seeder — loads synthetic_org.json fixture into the database.

Usage:
    python -m app.cli.seed
    python -m app.cli.seed --fixture tests/fixtures/synthetic_org.json
"""

import asyncio
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from uuid import uuid4

from sqlalchemy import select

from app.db.session import async_session_factory
from app.db.models import (
    Organisation, User, Signal, InterviewSession,
    ProcessNode, ProcessEdge, Bottleneck, MirrorReport,
)


async def seed_database(fixture_path: str = None):
    """Load the synthetic org fixture into the database."""
    if fixture_path is None:
        fixture_path = str(Path(__file__).parent.parent.parent / "tests" / "fixtures" / "synthetic_org.json")

    print(f"📦 Loading fixture from: {fixture_path}")
    data = json.loads(Path(fixture_path).read_text(encoding="utf-8"))

    async with async_session_factory() as session:
        org_data = data["organisation"]

        # Check if org already exists
        existing = await session.execute(
            select(Organisation).where(Organisation.slug == org_data["slug"])
        )
        if existing.scalar_one_or_none():
            print(f"⚠️  Organisation '{org_data['name']}' already exists. Skipping.")
            return

        # 1. Create organisation
        org_id = uuid4()
        org = Organisation(
            id=org_id,
            name=org_data["name"],
            slug=org_data["slug"],
            plan=org_data.get("plan", "diagnostic"),
            employee_count=org_data.get("employee_count", 50),
            data_region=org_data.get("data_region", "eu-west"),
        )
        session.add(org)
        print(f"✅ Created org: {org.name} ({org.employee_count} employees)")

        # 2. Create users
        user_map = {}
        for u in data.get("users", []):
            uid = uuid4()
            user = User(
                id=uid, org_id=org_id,
                email=u["email"],
                full_name=u.get("full_name", u["email"].split("@")[0]),
                role=u.get("role", "member"),
            )
            session.add(user)
            user_map[u["email"]] = uid
        print(f"✅ Created {len(user_map)} users")

        # 3. Create signals
        now = datetime.utcnow()
        signal_count = 0
        for s in data.get("signals", []):
            # Parse relative time (e.g., "-2h", "-1d 4h")
            occurred = _parse_relative_time(s.get("occurred_at", "-1h"), now)
            signal = Signal(
                id=uuid4(), org_id=org_id,
                source=s["source"],
                signal_type=s.get("signal_type", "message"),
                external_id=s.get("external_id"),
                content_text=s["content"],
                actor_email=s.get("actor", "[Unknown]"),
                occurred_at=occurred,
                is_pii_stripped=True,
                metadata_=s.get("metadata_", {}),
            )
            session.add(signal)
            signal_count += 1
        print(f"✅ Created {signal_count} signals")

        # 4. Create interviews
        iv_count = 0
        for iv in data.get("interviews", []):
            interview = InterviewSession(
                id=uuid4(), org_id=org_id,
                interviewee_id=user_map.get(iv.get("interviewee")),
                status=iv.get("status", "completed"),
                scheduled_at=now - timedelta(days=5),
                started_at=now - timedelta(days=5) if iv["status"] == "completed" else None,
                completed_at=now - timedelta(days=5) + timedelta(seconds=iv.get("duration_sec", 0)) if iv["status"] == "completed" else None,
                duration_sec=iv.get("duration_sec"),
                focus_areas=iv.get("focus_areas", []),
                ai_summary=iv.get("ai_summary"),
                consent_given=True,
                consent_version=iv.get("consent_version", "1.0"),
            )
            session.add(interview)
            iv_count += 1
        print(f"✅ Created {iv_count} interviews")

        # 5. Create process nodes
        node_map = {}
        x_start, y_start = 50, 100
        for i, n in enumerate(data.get("process_nodes", [])):
            nid = uuid4()
            node = ProcessNode(
                id=nid, org_id=org_id,
                name=n["name"],
                department=n.get("department"),
                node_type=n.get("node_type", "process"),
                owner_role=n.get("owner_role"),
                avg_delay_days=n.get("avg_delay_days", 0),
                annual_cost_eur=n.get("annual_cost_eur", 0),
                confidence=n.get("confidence", 0.5),
                x_pos=x_start + (i % 4) * 250,
                y_pos=y_start + (i // 4) * 200,
            )
            session.add(node)
            node_map[n["name"]] = nid
        print(f"✅ Created {len(node_map)} process nodes")

        # 6. Create bottlenecks
        bn_count = 0
        for b in data.get("bottlenecks", []):
            bottleneck = Bottleneck(
                id=uuid4(), org_id=org_id,
                process_name=b.get("process"),
                severity=b["severity"],
                title=b["title"],
                description=b["description"],
                avg_delay_days=0,
                annual_cost_eur=b.get("annual_cost_eur", 0),
                suggested_actions=b.get("suggested_actions", []),
                status="open",
            )
            session.add(bottleneck)
            bn_count += 1
        print(f"✅ Created {bn_count} bottlenecks")

        # 7. Create initial Mirror Report
        report = MirrorReport(
            id=uuid4(), org_id=org_id, version=1,
            executive_summary=f"{org_data['name']} ({org_data['employee_count']} employees) analysis identified {bn_count} bottlenecks with an estimated total annual cost of €{sum(b.get('annual_cost_eur', 0) for b in data.get('bottlenecks', [])): ,.0f}.",
            process_graph={"nodes": len(node_map), "edges": 0},
            kpis={
                "total_bottlenecks": bn_count,
                "total_annual_cost_eur": sum(b.get("annual_cost_eur", 0) for b in data.get("bottlenecks", [])),
                "avg_confidence": round(sum(n.get("confidence", 0.5) for n in data.get("process_nodes", [])) / max(len(data.get("process_nodes", [])), 1), 2),
            },
            generated_at=now,
        )
        session.add(report)
        print("✅ Created Mirror Report v1")

        await session.commit()
        print(f"\n🎉 Seeding complete! Org: {org.name} (id: {org_id})")


def _parse_relative_time(time_str: str, reference: datetime) -> datetime:
    """Parse relative time strings like '-2h', '-1d 4h', '-3d'."""
    if not time_str.startswith("-"):
        try:
            return datetime.fromisoformat(time_str)
        except ValueError:
            return reference - timedelta(hours=1)

    time_str = time_str[1:]  # Remove leading -
    days = 0
    hours = 0

    parts = time_str.strip().split()
    for part in parts:
        if part.endswith("d"):
            days = int(part[:-1])
        elif part.endswith("h"):
            hours = int(part[:-1])

    return reference - timedelta(days=days, hours=hours)


if __name__ == "__main__":
    fixture = sys.argv[1] if len(sys.argv) > 1 else None
    asyncio.run(seed_database(fixture))
