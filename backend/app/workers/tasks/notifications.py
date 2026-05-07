"""Celery tasks for notifications and alerting."""

import asyncio
import logging
from datetime import datetime, timedelta

from celery import shared_task
from sqlalchemy import select, func

from app.db.models import Bottleneck, Organisation, Signal, User
from app.db.session import async_session_maker
from app.modules.notifications.email import send_critical_bottleneck_alert, send_daily_digest

logger = logging.getLogger(__name__)


@shared_task(name="notifications.trigger_bottleneck_alert")
def trigger_bottleneck_alert(bottleneck_id: str):
    """Trigger an email alert for a newly detected critical bottleneck."""
    
    async def _run():
        async with async_session_maker() as session:
            result = await session.execute(
                select(Bottleneck, Organisation)
                .join(Organisation, Bottleneck.org_id == Organisation.id)
                .where(Bottleneck.id == bottleneck_id)
            )
            row = result.first()
            if not row:
                return
            
            bottleneck, org = row
            
            # Find org owners
            owners_result = await session.execute(
                select(User).where(User.org_id == org.id, User.role == "owner")
            )
            owners = owners_result.scalars().all()
            
            for owner in owners:
                await send_critical_bottleneck_alert(
                    to_email=owner.email,
                    org_name=org.name,
                    bottleneck_title=bottleneck.title,
                    severity=bottleneck.severity,
                    annual_cost=float(bottleneck.annual_cost_eur or 0)
                )

    asyncio.run(_run())


@shared_task(name="notifications.send_daily_digests")
def send_daily_digests():
    """Send daily digest emails to all organization owners."""
    
    async def _run():
        async with async_session_maker() as session:
            orgs_result = await session.execute(select(Organisation))
            orgs = orgs_result.scalars().all()
            
            yesterday = datetime.utcnow() - timedelta(days=1)
            
            for org in orgs:
                # Get stats
                bottleneck_count = await session.scalar(
                    select(func.count(Bottleneck.id))
                    .where(Bottleneck.org_id == org.id, Bottleneck.status == "open")
                ) or 0
                
                total_cost = float(await session.scalar(
                    select(func.sum(Bottleneck.annual_cost_eur))
                    .where(Bottleneck.org_id == org.id, Bottleneck.status == "open")
                ) or 0.0)
                
                new_signals = await session.scalar(
                    select(func.count(Signal.id))
                    .where(Signal.org_id == org.id, Signal.ingested_at >= yesterday)
                ) or 0
                
                # If nothing new and no bottlenecks, skip
                if new_signals == 0 and bottleneck_count == 0:
                    continue
                
                # Get owners
                owners_result = await session.execute(
                    select(User).where(User.org_id == org.id, User.role == "owner")
                )
                owners = owners_result.scalars().all()
                
                for owner in owners:
                    await send_daily_digest(
                        to_email=owner.email,
                        org_name=org.name,
                        active_bottlenecks=bottleneck_count,
                        total_cost=total_cost,
                        new_signals=new_signals
                    )

    asyncio.run(_run())
