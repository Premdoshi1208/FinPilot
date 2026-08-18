from __future__ import annotations

import logging
from datetime import datetime, timezone

from app.db.database import SessionLocal
from app.models.agent import AgentEvent


logger = logging.getLogger(__name__)


def emit_event(run_id: int, agent: str, status: str, message: str | None = None) -> None:
    db = SessionLocal()
    try:
        db.add(
            AgentEvent(
                run_id=run_id,
                agent=agent,
                status=status,
                message=message,
                created_at=datetime.now(timezone.utc),
            )
        )
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("failed to persist agent event run_id=%s agent=%s", run_id, agent)
    finally:
        db.close()
