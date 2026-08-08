"""LangGraph coordinator for multi-agent review analysis."""

from __future__ import annotations

from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from app.agents.specialists import AGENT_SPECS, run_openai_agent
from app.core.config import Settings
from app.schemas.analyze import AgentFinding, AnalyzeRequest, AnalyzeResponse, CodeChunkIn


class GraphState(TypedDict):
    categories: list[str]
    chunks: list[CodeChunkIn]
    findings: list[AgentFinding]
    available: bool
    message: str | None


class AICoordinator:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.agents = tuple(spec["name"] for spec in AGENT_SPECS.values())
        self._graph = self._build_graph()

    def status(self) -> dict[str, object]:
        return {
            "ready": True,
            "agents": list(self.agents),
            "openai_configured": self.settings.openai_configured,
            "model": self.settings.openai_model if self.settings.openai_configured else None,
        }

    def _build_graph(self):
        graph = StateGraph(GraphState)

        def prepare_context(state: GraphState) -> dict:
            if not self.settings.openai_configured:
                return {
                    "available": False,
                    "message": "AI analysis unavailable: OPENAI_API_KEY is not configured.",
                    "findings": [],
                }
            if not state["chunks"]:
                return {
                    "available": True,
                    "message": "No code chunks provided.",
                    "findings": [],
                }
            return {"available": True, "message": None}

        def run_agents(state: GraphState) -> dict:
            if not state.get("available"):
                return {"findings": []}
            findings: list[AgentFinding] = []
            selected = state["categories"] or list(AGENT_SPECS.keys())
            for category in selected:
                if category not in AGENT_SPECS:
                    continue
                findings.extend(
                    run_openai_agent(self.settings, category, state["chunks"])
                )
            return {"findings": findings}

        def aggregate(state: GraphState) -> dict:
            seen: set[str] = set()
            unique: list[AgentFinding] = []
            for finding in state.get("findings") or []:
                key = f"{finding.file_path}|{finding.line_number}|{finding.title.lower()}"
                if key in seen:
                    continue
                seen.add(key)
                unique.append(finding)
            return {"findings": unique}

        graph.add_node("prepare_context", prepare_context)
        graph.add_node("run_agents", run_agents)
        graph.add_node("aggregate", aggregate)
        graph.add_edge(START, "prepare_context")
        graph.add_edge("prepare_context", "run_agents")
        graph.add_edge("run_agents", "aggregate")
        graph.add_edge("aggregate", END)
        return graph.compile()

    def analyze(self, request: AnalyzeRequest) -> AnalyzeResponse:
        result = self._graph.invoke(
            {
                "categories": request.categories,
                "chunks": request.chunks,
                "findings": [],
                "available": True,
                "message": None,
            }
        )
        return AnalyzeResponse(
            available=bool(result.get("available")),
            message=result.get("message"),
            findings=list(result.get("findings") or []),
        )
