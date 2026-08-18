AGENT_DEFINITIONS: list[tuple[str, str]] = [
    ("supervisor", "Supervisor"),
    ("spending", "Spending Agent"),
    ("subscription", "Subscription Agent"),
    ("cash_flow", "Cash Flow Agent"),
    ("risk", "Risk Agent"),
    ("advisor", "Advisor Agent"),
]

AGENT_IDS = [agent_id for agent_id, _ in AGENT_DEFINITIONS]
AGENT_NAMES = dict(AGENT_DEFINITIONS)

MAX_PAGE_SIZE = 200
DEFAULT_PAGE_SIZE = 50
MAX_CSV_BYTES = 5 * 1024 * 1024
ALLOWED_CSV_CONTENT_TYPES = {
    "text/csv",
    "application/csv",
    "text/plain",
    "application/vnd.ms-excel",
    "application/octet-stream",
}
