"""The web chat: the page, and the API behind it.

There is no login, as in the Marketplace Insights dashboard, so it only listens on this computer.
"""

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Any
from uuid import UUID

from fastapi import FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StringConstraints
from starlette.middleware.trustedhost import TrustedHostMiddleware

from agent.integrations.web.runs import Answer, Runs
from agent.integrations.web.store import Busy, NotFound, Store
from agent.loop.run import answer as answer_question

STATIC = Path(__file__).parent / "static"
# The page may load the pinned chart and Markdown libraries, and talk to this server only. Even if
# text from the data ended up as code, it could not send anything out.
PAGE_POLICY = (
    "default-src 'none'; script-src 'self' https://cdn.jsdelivr.net/npm/; "
    "style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src data:; "
    "form-action 'none'; base-uri 'none'; frame-ancestors 'none'"
)


class Question(BaseModel):
    question: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)
    ]
    conversation_id: UUID | None = None  # none starts a new conversation


def create_app(database_url: str, answer: Answer = answer_question) -> FastAPI:
    store = Store(database_url)
    runs = Runs(store, answer)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        await store.open()
        yield
        await runs.stop_all()
        await store.close()

    app = FastAPI(title="Analytics agent", lifespan=lifespan)
    # Without this, a web page elsewhere could reach the chat by pointing its own name at this
    # computer.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])

    @app.exception_handler(NotFound)
    async def not_found(_: Request, __: NotFound) -> JSONResponse:
        return JSONResponse({"detail": "This chat does not exist any more."}, status_code=404)

    @app.get("/api/conversations")
    async def list_conversations() -> list[dict[str, Any]]:
        return await store.conversations()

    @app.get("/api/conversations/{conversation_id}")
    async def get_conversation(conversation_id: UUID) -> dict[str, Any]:
        return await store.conversation(conversation_id)

    @app.delete("/api/conversations/{conversation_id}", status_code=204)
    async def delete_conversation(conversation_id: UUID) -> None:
        await runs.delete_conversation(conversation_id)

    @app.post("/api/turns", status_code=202)
    async def ask(body: Question) -> dict[str, Any]:
        try:
            return await runs.start(body.question, body.conversation_id)
        except Busy:
            raise HTTPException(409, "This chat is still answering your last question.") from None

    @app.get("/api/turns/{turn_id}/events")
    async def follow(turn_id: UUID) -> StreamingResponse:
        await store.turn(turn_id)  # a 404 has to come before the stream starts

        async def events() -> AsyncIterator[str]:
            async for event in runs.follow(turn_id):
                yield f"data: {json.dumps(jsonable_encoder(event), ensure_ascii=False)}\n\n"

        headers = {"Cache-Control": "no-store", "X-Accel-Buffering": "no"}
        return StreamingResponse(events(), media_type="text/event-stream", headers=headers)

    @app.post("/api/turns/{turn_id}/stop", status_code=204)
    async def stop(turn_id: UUID) -> None:
        await runs.stop(turn_id)

    app.mount("/static", FreshFiles(directory=STATIC), name="static")

    @app.get("/", include_in_schema=False)
    @app.get("/c/{conversation_id}", include_in_schema=False)
    async def page(conversation_id: UUID | None = None) -> FileResponse:
        headers = {"Cache-Control": "no-cache", "Content-Security-Policy": PAGE_POLICY}
        return FileResponse(STATIC / "index.html", headers=headers)

    return app


class FreshFiles(StaticFiles):
    """The browser asks before reusing a script, so an update shows at once."""

    def file_response(self, *args: Any, **kwargs: Any) -> Any:
        response = super().file_response(*args, **kwargs)
        response.headers["Cache-Control"] = "no-cache"
        return response
