from app.schemas.transaction import CamelModel


class AgentRunRead(CamelModel):
    id: str
    status: str
    started_at: str | None = None
    completed_at: str | None = None
    agents: list[str] | None = None


class AgentEventRead(CamelModel):
    run_id: str
    agent: str
    status: str
    message: str | None = None
    timestamp: str
