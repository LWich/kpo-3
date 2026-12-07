from pathlib import Path

from sqlalchemy import URL, Table
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.pool import NullPool
from sqlalchemy.schema import CreateIndex, CreateTable


def sqlite_engine(path: Path) -> AsyncEngine:
    return create_async_engine(
        URL.create("sqlite+aiosqlite", database=str(path)),
        poolclass=NullPool,
    )


async def initialize_table(engine: AsyncEngine, path: Path, table: Table) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    async with engine.begin() as connection:
        await connection.execute(CreateTable(table, if_not_exists=True))
        for index in table.indexes:
            await connection.execute(CreateIndex(index, if_not_exists=True))
