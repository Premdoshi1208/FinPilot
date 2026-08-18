from __future__ import annotations

import asyncio
import json
import logging

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.events import emit_event
from app.agents.runner import execute_agent_run
from app.db.database import SessionLocal, get_db
from app.models.agent import AgentEvent, AgentRun
from app.schemas.agent import AgentEventRead, AgentRunRead
from app.schemas.dashboard import AgentRead
from app.services.dashboard import build_agent_statuses, transaction_count
from app.services.serializers import agent_event_to_read, agent_run_to_read


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1/agents", tags=["agents"])


@router.get("", response_model=list[AgentRead])
def list_agents(db: Session = Depends(get_db)) -> list[AgentRead]:
    return build_agent_statuses(db, transaction_count(db) > 0)


@router.get("/runs", response_model=list[AgentRunRead])
def list_runs(db: Session = Depends(get_db)) -> list[AgentRunRead]:
    rows = db.scalars(select(AgentRun).order_by(AgentRun.id.desc()).limit(20)).all()
    return [agent_run_to_read(row) for row in rows]


@router.get("/events", response_model=list[AgentEventRead])
def list_events(
    runId: str | None = None,
    db: Session = Depends(get_db),
) -> list[AgentEventRead]:
    stmt = select(AgentEvent).order_by(AgentEvent.id.desc()).limit(100)
    if runId:
        try:
            run_id = int(runId)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="runId must be an integer") from exc
        stmt = (
            select(AgentEvent)
            .where(AgentEvent.run_id == run_id)
            .order_by(AgentEvent.id.asc())
            .limit(200)
        )
    rows = list(db.scalars(stmt).all())
    if runId:
        return [agent_event_to_read(row) for row in rows]
    return [agent_event_to_read(row) for row in reversed(rows)]


@router.post("/run", response_model=AgentRunRead, status_code=202)
def start_run(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> AgentRunRead:
    active = db.scalar(
        select(AgentRun).where(AgentRun.status.in_(("queued", "running"))).limit(1)
    )
    if active is not None:
        raise HTTPException(status_code=409, detail="An analysis is already running")

    run = AgentRun(status="queued")
    db.add(run)
    db.commit()
    db.refresh(run)
    emit_event(run.id, "supervisor", "queued", "Financial analysis queued.")
    logger.info("agent run queued run_id=%s", run.id)
    background_tasks.add_task(execute_agent_run, run.id)
    return agent_run_to_read(run)


@router.get("/events/stream")
async def stream_events(runId: str | None = Query(default=None)) -> StreamingResponse:
    run_id: int | None = None
    if runId:
        try:
            run_id = int(runId)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="runId must be an integer") from exc

    async def generate():
        last_id = 0
        idle = 0
        while True:
            db = SessionLocal()
            try:
                stmt = select(AgentEvent).where(AgentEvent.id > last_id).order_by(AgentEvent.id.asc())
                target_run = run_id
                if target_run is None:
                    latest = db.scalar(select(AgentRun).order_by(AgentRun.id.desc()).limit(1))
                    target_run = latest.id if latest is not None else None
                if target_run is not None:
                    stmt = stmt.where(AgentEvent.run_id == target_run)
                events = db.scalars(stmt).all()
                for event in events:
                    last_id = event.id
                    idle = 0
                    payload = agent_event_to_read(event).model_dump(by_alias=True)
                    yield f"data: {json.dumps(payload)}\n\n"

                run = db.get(AgentRun, target_run) if target_run is not None else None
                if run is not None and run.status in {"completed", "failed"}:
                    remaining = db.scalar(
                        select(AgentEvent.id)
                        .where(AgentEvent.run_id == run.id, AgentEvent.id > last_id)
                        .limit(1)
                    )
                    if remaining is None:
                        yield f"data: {json.dumps({'type': 'done', 'runId': str(run.id)})}\n\n"
                        return
            finally:
                db.close()

            await asyncio.sleep(0.4)
            idle += 1
            if idle > 150:
                yield f"data: {json.dumps({'type': 'done'})}\n\n"
                return

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
