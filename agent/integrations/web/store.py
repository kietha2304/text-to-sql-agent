"""The chat history in Postgres."""

from pathlib import Path
from typing import Any
from uuid import UUID

from psycopg.errors import ForeignKeyViolation, UniqueViolation
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from psycopg_pool import AsyncConnectionPool

SCHEMA = (Path(__file__).parent / "schema.sql").read_text()
TITLE_LENGTH = 80
INTERRUPTED = [
    {"type": "text", "text": "The server stopped before this was answered. Please ask again."}
]

Row = dict[str, Any]


class Busy(Exception):
    """The conversation is still answering its last question."""


class NotFound(Exception):
    pass


class Store:
    def __init__(self, url: str):
        self.pool = AsyncConnectionPool(
            url, min_size=1, max_size=5, open=False, kwargs={"row_factory": dict_row}
        )

    async def open(self) -> None:
        await self.pool.open(wait=True, timeout=10)
        async with self.pool.connection() as connection:
            await connection.execute(SCHEMA)
            # Nothing is running yet, so these were cut off when the server last stopped.
            await connection.execute(
                "UPDATE turns SET status = 'failed', blocks = %s, finished_at = NOW() "
                "WHERE status = 'running'",
                [Jsonb(INTERRUPTED)],
            )

    async def close(self) -> None:
        await self.pool.close()

    async def conversations(self) -> list[Row]:
        return await self.fetch(
            "SELECT id, title, updated_at FROM conversations ORDER BY updated_at DESC LIMIT 200"
        )

    async def conversation(self, conversation_id: UUID) -> Row:
        found = await self.fetch(
            "SELECT id, title, updated_at FROM conversations WHERE id = %s", [conversation_id]
        )
        if not found:
            raise NotFound
        return {**found[0], "turns": await self.turns(conversation_id)}

    async def turns(self, conversation_id: UUID) -> list[Row]:
        return await self.fetch(
            "SELECT * FROM turns WHERE conversation_id = %s ORDER BY started_at", [conversation_id]
        )

    async def turn(self, turn_id: UUID) -> Row:
        found = await self.fetch("SELECT * FROM turns WHERE id = %s", [turn_id])
        if not found:
            raise NotFound
        return found[0]

    async def start_turn(self, question: str, conversation_id: UUID | None) -> Row:
        """Save the question, in a new conversation if none is given."""
        async with self.pool.connection() as connection:
            if conversation_id is None:
                title = " ".join(question.split())[:TITLE_LENGTH]
                cursor = await connection.execute(
                    "INSERT INTO conversations (title) VALUES (%s) RETURNING id", [title]
                )
                conversation_id = (await cursor.fetchone())["id"]
            else:
                await connection.execute(
                    "UPDATE conversations SET updated_at = NOW() WHERE id = %s", [conversation_id]
                )
            try:
                cursor = await connection.execute(
                    "INSERT INTO turns (conversation_id, question) VALUES (%s, %s) RETURNING *",
                    [conversation_id, question],
                )
            except UniqueViolation:
                raise Busy from None
            except ForeignKeyViolation:
                raise NotFound from None
            return await cursor.fetchone()

    async def finish_turn(
        self, turn_id: UUID, status: str, blocks: list, steps: list
    ) -> Row | None:
        """Save the reply. Returns nothing if the conversation was deleted meanwhile."""
        found = await self.fetch(
            "UPDATE turns SET status = %s, blocks = %s, steps = %s, finished_at = NOW() "
            "WHERE id = %s RETURNING *",
            [status, Jsonb(blocks), Jsonb(steps), turn_id],
        )
        return found[0] if found else None

    async def delete_conversation(self, conversation_id: UUID) -> None:
        await self.fetch("DELETE FROM conversations WHERE id = %s RETURNING id", [conversation_id])

    async def fetch(self, sql: str, values: list | None = None) -> list[Row]:
        async with self.pool.connection() as connection:
            return await (await connection.execute(sql, values)).fetchall()
