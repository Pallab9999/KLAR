"""Email notification service using Resend."""

import logging
import resend

from app.config import settings

logger = logging.getLogger(__name__)

# Initialize Resend if key is provided
if getattr(settings, "RESEND_API_KEY", None):
    resend.api_key = settings.RESEND_API_KEY
    _resend_active = True
else:
    _resend_active = False
    logger.warning("RESEND_API_KEY not set. Email notifications will be mocked.")


async def send_critical_bottleneck_alert(to_email: str, org_name: str, bottleneck_title: str, severity: str, annual_cost: float):
    """Send an alert when a critical bottleneck is detected."""
    subject = f"[{org_name}] Critical Bottleneck Detected: {bottleneck_title}"
    
    html_content = f"""
    <h2>Critical Friction Alert</h2>
    <p>A new <strong>{severity}</strong> bottleneck has been detected in {org_name}'s workflows.</p>
    <div style="padding: 16px; background: #fee2e2; border-left: 4px solid #ef4444; margin: 16px 0;">
        <h3 style="margin-top: 0;">{bottleneck_title}</h3>
        <p>Estimated annual cost of friction: <strong>€{annual_cost:,.2f}</strong></p>
    </div>
    <p>Please review the full context and suggested actions in the KLAR dashboard.</p>
    <a href="{settings.FRONTEND_URL}/dashboard" style="display: inline-block; padding: 10px 20px; background: #6366f1; color: white; text-decoration: none; border-radius: 6px;">View Dashboard</a>
    """

    if _resend_active:
        try:
            resend.Emails.send({
                "from": "KLAR Alerts <alerts@klar-ai.com>",
                "to": to_email,
                "subject": subject,
                "html": html_content
            })
            logger.info(f"Sent bottleneck alert to {to_email}")
        except Exception as e:
            logger.error(f"Failed to send email via Resend: {e}")
    else:
        logger.info(f"[MOCK EMAIL] To: {to_email} | Subject: {subject}")


async def send_daily_digest(to_email: str, org_name: str, active_bottlenecks: int, total_cost: float, new_signals: int):
    """Send a daily digest to org owners."""
    subject = f"[{org_name}] KLAR Daily Digest"
    
    html_content = f"""
    <h2>Daily Organizational Intelligence Digest</h2>
    <p>Here is your summary for <strong>{org_name}</strong>:</p>
    <ul>
        <li><strong>Active Bottlenecks:</strong> {active_bottlenecks}</li>
        <li><strong>Total Estimated Friction Cost:</strong> €{total_cost:,.2f}</li>
        <li><strong>New Signals Ingested (24h):</strong> {new_signals}</li>
    </ul>
    <p>Log in to view the latest Mirror Report updates.</p>
    """

    if _resend_active:
        try:
            resend.Emails.send({
                "from": "KLAR Daily <digest@klar-ai.com>",
                "to": to_email,
                "subject": subject,
                "html": html_content
            })
            logger.info(f"Sent daily digest to {to_email}")
        except Exception as e:
            logger.error(f"Failed to send email via Resend: {e}")
    else:
        logger.info(f"[MOCK EMAIL] To: {to_email} | Subject: {subject}")
