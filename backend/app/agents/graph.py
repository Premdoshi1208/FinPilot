from langgraph.graph import END, START, StateGraph

from app.agents.advisor import advisor_node
from app.agents.cash_flow import cash_flow_node
from app.agents.risk import risk_node
from app.agents.spending import spending_node
from app.agents.state import FinPilotState
from app.agents.subscription import subscription_node
from app.agents.supervisor import supervisor_node

GRAPH_NODE_NAMES = (
    "supervisor",
    "spending",
    "subscription",
    "cash_flow",
    "risk",
    "advisor",
)

_graph = None


def build_graph():
    builder = StateGraph(FinPilotState)
    builder.add_node("supervisor", supervisor_node)
    builder.add_node("spending", spending_node)
    builder.add_node("subscription", subscription_node)
    builder.add_node("cash_flow", cash_flow_node)
    builder.add_node("risk", risk_node)
    builder.add_node("advisor", advisor_node)

    builder.add_edge(START, "supervisor")
    builder.add_edge("supervisor", "spending")
    builder.add_edge("supervisor", "subscription")
    builder.add_edge("supervisor", "cash_flow")
    builder.add_edge("spending", "risk")
    builder.add_edge("subscription", "risk")
    builder.add_edge("cash_flow", "risk")
    builder.add_edge("risk", "advisor")
    builder.add_edge("advisor", END)
    return builder.compile()


def get_graph():
    global _graph
    if _graph is None:
        _graph = build_graph()
    return _graph
