from __future__ import annotations

import logging
from datetime import datetime, timezone

from app.agents.events import emit_event
from app.agents.graph import get_graph
from app.db.database import SessionLocal
from app.models.agent import AgentRun
from app.services.insight_builder import persist_insights_from_state


logger = logging.getLogger(__name__)


def execute_agent_run(run_id: int) -> None:
    logger.info("agent run start run_id=%s", run_id)
    started = datetime.now(timezone.utc)
    db = SessionLocal()
    try:
        run = db.get(AgentRun, run_id)
        if run is None:
            logger.error("agent run missing run_id=%s", run_id)
            return
        run.status = "running"
        run.started_at = started
        db.commit()

        result = get_graph().invoke({"run_id": run_id, "errors": []})
        persist_insights_from_state(db, result)

        run = db.get(AgentRun, run_id)
        if run is not None:
            completed = datetime.now(timezone.utc)
            run.status = "completed"
            run.completed_at = completed
            run.duration_ms = int((completed - started).total_seconds() * 1000)
            db.commit()
            logger.info(
                "agent run complete run_id=%s duration_ms=%s",
                run_id,
                run.duration_ms,
            )
    except Exception:
        logger.exception("agent run failed run_id=%s", run_id)
        db.rollback()
        run = db.get(AgentRun, run_id)
        if run is not None:
            run.status = "failed"
            run.error = "Agent run failed"
            run.completed_at = datetime.now(timezone.utc)
            run.duration_ms = int(
                (run.completed_at - (run.started_at or started)).total_seconds() * 1000
            )
            db.commit()
        emit_event(run_id, "supervisor", "failed", "Financial analysis failed.")
    finally:
        db.close()
