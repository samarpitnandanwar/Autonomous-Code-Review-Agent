"""LangGraph chat assistant for CodeGuardian developer Q&A."""

from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from app.agents.chat_prompts import SYSTEM_PROMPT, build_user_prompt, classify_question
from app.core.config import Settings
from app.core.logging import get_logger
from app.schemas.chat import ChatRequest, ChatResponse

logger = get_logger(__name__)


class ChatGraphState(TypedDict):
    message: str
    history: list[dict[str, str]]
    context: dict[str, Any]
    category: str
    available: bool
    reply: str | None
    notice: str | None


class ChatAssistant:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._graph = self._build_graph()

    def _build_graph(self):
        graph = StateGraph(ChatGraphState)

        def load_context(state: ChatGraphState) -> dict:
            if not self.settings.openai_configured:
                return {
                    "available": False,
                    "notice": "AI assistance is currently unavailable.",
                    "reply": None,
                }
            context = state.get("context") or {}
            # Soft truncate oversized context payloads.
            excerpts = list(context.get("source_excerpts") or [])
            trimmed = []
            total = 0
            for item in excerpts:
                content = str(item.get("content") or "")
                if total + len(content) > 20000:
                    remaining = max(0, 20000 - total)
                    if remaining:
                        copy = dict(item)
                        copy["content"] = content[:remaining]
                        trimmed.append(copy)
                    break
                trimmed.append(item)
                total += len(content)
            context = {**context, "source_excerpts": trimmed}
            return {"available": True, "context": context, "notice": None}

        def classify(state: ChatGraphState) -> dict:
            if not state.get("available"):
                return {}
            return {"category": classify_question(state["message"])}

        def generate_response(state: ChatGraphState) -> dict:
            if not state.get("available"):
                return {"reply": None}
            try:
                from langchain_openai import ChatOpenAI
                from langchain_core.messages import HumanMessage, SystemMessage
            except Exception:  # noqa: BLE001
                return {
                    "available": False,
                    "notice": "AI assistance is currently unavailable.",
                    "reply": None,
                }

            prompt = build_user_prompt(
                message=state["message"],
                category=state.get("category") or "EXPLANATION",
                context=state.get("context") or {},
                history=state.get("history") or [],
            )
            model = ChatOpenAI(
                api_key=self.settings.openai_api_key,
                model=self.settings.openai_model,
                temperature=0.2,
            )
            result = model.invoke(
                [
                    SystemMessage(content=SYSTEM_PROMPT),
                    HumanMessage(content=prompt),
                ]
            )
            content = getattr(result, "content", None)
            reply = content.strip() if isinstance(content, str) else str(content or "").strip()
            if not reply:
                return {
                    "available": False,
                    "notice": "AI assistance returned an empty response.",
                    "reply": None,
                }
            return {"reply": reply}

        def validate_response(state: ChatGraphState) -> dict:
            reply = state.get("reply")
            if not state.get("available"):
                return {}
            if not reply or not str(reply).strip():
                return {
                    "available": False,
                    "notice": "AI assistance returned an empty response.",
                    "reply": None,
                }
            # Keep response bounded.
            text = str(reply).strip()
            if len(text) > 12000:
                text = text[:11997] + "..."
            return {"reply": text}

        graph.add_node("load_context", load_context)
        graph.add_node("classify", classify)
        graph.add_node("generate_response", generate_response)
        graph.add_node("validate_response", validate_response)
        graph.add_edge(START, "load_context")
        graph.add_edge("load_context", "classify")
        graph.add_edge("classify", "generate_response")
        graph.add_edge("generate_response", "validate_response")
        graph.add_edge("validate_response", END)
        return graph.compile()

    def chat(self, request: ChatRequest) -> ChatResponse:
        history = [
            {
                "role": item.role.lower(),
                "content": item.content,
            }
            for item in request.history
        ]
        result = self._graph.invoke(
            {
                "message": request.message,
                "history": history,
                "context": request.context or {},
                "category": "EXPLANATION",
                "available": True,
                "reply": None,
                "notice": None,
            }
        )
        available = bool(result.get("available"))
        return ChatResponse(
            available=available,
            reply=result.get("reply") if available else None,
            message=None if available else (result.get("notice") or "AI assistance is currently unavailable."),
            category=result.get("category"),
        )
