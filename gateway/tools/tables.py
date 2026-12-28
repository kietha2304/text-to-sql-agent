from pydantic import BaseModel

from gateway.pipeline import Gateway
from gateway.tools.metrics import find


class ColumnInfo(BaseModel):
    name: str
    type: str
    description: str


class TableInfo(BaseModel):
    name: str
    description: str
    columns: list[ColumnInfo]


def describe_table(gateway: Gateway, table: str) -> TableInfo:
    found = find(table, gateway.catalog.tables, "table")
    return TableInfo(
        name=found.name,
        description=found.description,
        columns=[ColumnInfo(**column) for column in found.columns],
    )
