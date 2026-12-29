"""Exercise the serving choice without a model or external service."""

from typing import TypedDict

from a2a.helpers import new_text_message
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import add_a2a_routes_to_fastapi, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCard, AgentInterface
from fastapi import FastAPI
from fastapi.testclient import TestClient
from langgraph.graph import StateGraph


class ProbeState(TypedDict):
    text: str


def reply(state: ProbeState) -> ProbeState:
    return {"text": f"received {state['text']}"}


class Probe(AgentExecutor):
    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        graph = StateGraph(ProbeState)
        graph.add_node("reply", reply)
        graph.set_entry_point("reply")
        graph.set_finish_point("reply")
        result = await graph.compile().ainvoke({"text": context.get_user_input()})
        await event_queue.enqueue_event(new_text_message(result["text"]))

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise NotImplementedError


def test_send_message() -> None:
    card = AgentCard(
        name="Probe",
        description="Local protocol test",
        version="1.0.0",
        supported_interfaces=[
            AgentInterface(
                url="http://testserver/a2a",
                protocol_binding="JSONRPC",
                protocol_version="1.0",
            )
        ],
    )
    handler = DefaultRequestHandler(Probe(), InMemoryTaskStore(), card)
    app = FastAPI()
    add_a2a_routes_to_fastapi(app, jsonrpc_routes=create_jsonrpc_routes(handler, "/a2a"))
    with TestClient(app) as client:
        response = client.post(
            "/a2a",
            headers={"A2A-Version": "1.0"},
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "SendMessage",
                "params": {
                    "message": {
                        "messageId": "probe",
                        "role": "ROLE_USER",
                        "parts": [{"text": "ping"}],
                    }
                },
            },
        )
    response.raise_for_status()
    body = response.json()
    assert "error" not in body, body
    message = body["result"]["message"]
    assert message["role"] == "ROLE_AGENT"
    assert message["parts"][0]["text"] == "received ping"
