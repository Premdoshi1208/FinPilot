from app.schemas.transaction import CamelModel


class ChatCitation(CamelModel):
    label: str
    source: str = ""


class ChatBreakdownRow(CamelModel):
    label: str
    value: str


class ChatBreakdown(CamelModel):
    title: str
    rows: list[ChatBreakdownRow]


class AgentTraceStep(CamelModel):
    agent: str
    status: str
    message: str | None = None


class ChatMessage(CamelModel):
    id: str
    role: str
    content: str
    created_at: str
    citations: list[ChatCitation] | None = None
    breakdown: ChatBreakdown | None = None
    traces: list[AgentTraceStep] | None = None
    streaming: bool | None = None
    follow_ups: list[str] | None = None


class ChatRequest(CamelModel):
    message: str
    conversation_id: str | None = None


class ChatResponse(CamelModel):
    conversation_id: str
    message: ChatMessage


class ChatAnswer(CamelModel):
    content: str
    citations: list[ChatCitation] = []
    follow_ups: list[str] = []
