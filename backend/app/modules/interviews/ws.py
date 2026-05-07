"""WebSocket endpoint for real-time interview sessions."""

import json
import logging
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import InterviewSession, User
from app.db.session import async_session_factory

logger = logging.getLogger(__name__)

router = APIRouter(tags=["interview-ws"])


@router.websocket("/ws/interview/{interview_id}")
async def interview_websocket(websocket: WebSocket, interview_id: str):
    """WebSocket for real-time interview communication.

    Protocol:
    - Client sends: {"type": "audio_chunk", "data": "<base64>"} or {"type": "text", "text": "..."}
    - Server sends: {"type": "transcript", "speaker": "user|ai", "text": "..."}
    - Server sends: {"type": "question", "text": "...", "exchange": N}
    - Server sends: {"type": "extraction", "processes": [...], "blockers": [...]}
    - Server sends: {"type": "complete", "summary": "..."}
    """
    await websocket.accept()

    # Validate interview exists
    async with async_session_factory() as session:
        result = await session.execute(
            select(InterviewSession).where(InterviewSession.id == interview_id)
        )
        interview = result.scalar_one_or_none()
        if not interview:
            await websocket.send_json({"type": "error", "message": "Interview not found"})
            await websocket.close()
            return

    transcript: list = []
    exchange_count = 0
    max_exchanges = 15

    # Send welcome
    welcome_question = "Thank you for joining this interview. I'd like to learn about your day-to-day work processes. Could you start by describing a typical workday for you?"
    await websocket.send_json({
        "type": "question",
        "text": welcome_question,
        "exchange": exchange_count,
        "max_exchanges": max_exchanges,
    })
    transcript.append({"role": "assistant", "text": welcome_question, "timestamp": datetime.utcnow().isoformat()})

    try:
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type", "")

            if msg_type == "text":
                user_text = data.get("text", "")
                exchange_count += 1

                # Add to transcript
                transcript.append({
                    "role": "user",
                    "text": user_text,
                    "timestamp": datetime.utcnow().isoformat(),
                })

                # Echo transcript entry
                await websocket.send_json({
                    "type": "transcript",
                    "speaker": "user",
                    "text": user_text,
                    "exchange": exchange_count,
                })

                # Generate AI response
                try:
                    from ai_pipeline.interview_agent import generate_interview_response

                    result = await generate_interview_response(
                        transcript=transcript,
                        org_context="Organizational intelligence analysis",
                        focus_areas=interview.focus_areas or [],
                    )

                    ai_text = result.get("next_question", "Could you elaborate on that?")
                    is_complete = result.get("is_complete", False) or exchange_count >= max_exchanges
                    extracted = result.get("extracted", {})

                    if extracted and any(extracted.values()):
                        await websocket.send_json({
                            "type": "extraction",
                            "processes": extracted.get("processes", []),
                            "blockers": extracted.get("blockers", []),
                            "handoffs": extracted.get("handoffs", []),
                        })

                except Exception as e:
                    logger.warning(f"AI response generation failed: {e}")
                    ai_text = _get_fallback_question(exchange_count)
                    is_complete = exchange_count >= max_exchanges
                    extracted = {}

                transcript.append({
                    "role": "assistant",
                    "text": ai_text,
                    "timestamp": datetime.utcnow().isoformat(),
                })

                if is_complete:
                    # Save transcript and send completion
                    async with async_session_factory() as session:
                        result = await session.execute(
                            select(InterviewSession).where(InterviewSession.id == interview_id)
                        )
                        iv = result.scalar_one_or_none()
                        if iv:
                            iv.transcript = transcript
                            iv.status = "completed"
                            iv.completed_at = datetime.utcnow()
                            iv.duration_sec = int((iv.completed_at - iv.started_at).total_seconds()) if iv.started_at else 0
                            await session.commit()

                    await websocket.send_json({
                        "type": "complete",
                        "summary": f"Interview completed after {exchange_count} exchanges.",
                        "transcript_length": len(transcript),
                    })
                    break
                else:
                    await websocket.send_json({
                        "type": "question",
                        "text": ai_text,
                        "exchange": exchange_count,
                        "max_exchanges": max_exchanges,
                    })

            elif msg_type == "audio_chunk":
                # In production: send to Whisper STT, get text, then process
                await websocket.send_json({
                    "type": "info",
                    "message": "Audio processing not yet configured. Please use text mode.",
                })

            elif msg_type == "end":
                async with async_session_factory() as session:
                    result = await session.execute(
                        select(InterviewSession).where(InterviewSession.id == interview_id)
                    )
                    iv = result.scalar_one_or_none()
                    if iv:
                        iv.transcript = transcript
                        iv.status = "completed"
                        iv.completed_at = datetime.utcnow()
                        iv.duration_sec = int((iv.completed_at - iv.started_at).total_seconds()) if iv.started_at else 0
                        await session.commit()

                await websocket.send_json({"type": "complete", "summary": "Interview ended by user."})
                break

    except WebSocketDisconnect:
        logger.info(f"Interview {interview_id} WebSocket disconnected")
        # Save partial transcript
        async with async_session_factory() as session:
            result = await session.execute(
                select(InterviewSession).where(InterviewSession.id == interview_id)
            )
            iv = result.scalar_one_or_none()
            if iv and transcript:
                iv.transcript = transcript
                iv.status = "interrupted"
                await session.commit()


def _get_fallback_question(exchange: int) -> str:
    """Fallback questions when AI is unavailable."""
    questions = [
        "Can you walk me through a recent project from start to finish?",
        "What tools or systems do you use most frequently in your daily work?",
        "When you need approval for something, what does that process look like?",
        "Are there any recurring tasks that feel unnecessarily complicated?",
        "How do you typically communicate with other departments?",
        "What information do you often find yourself waiting for?",
        "Can you describe a recent situation where a process felt inefficient?",
        "How does work get handed off between your team and other teams?",
        "What are the most common bottlenecks you encounter?",
        "If you could change one thing about how work flows through your team, what would it be?",
        "How do you handle urgent requests or escalations?",
        "What documentation or knowledge is often hard to find?",
        "Are there informal processes that aren't officially documented?",
        "How has the way you work changed in the last 6 months?",
        "Thank you for sharing these insights. Is there anything else about your work processes you'd like to mention?",
    ]
    idx = min(exchange, len(questions) - 1)
    return questions[idx]
