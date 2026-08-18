from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_serializer
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        ser_json_by_alias=True,
    )


class TransactionRead(CamelModel):
    """Response shape matching the frontend Transaction contract."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
        ser_json_by_alias=True,
    )

    id: str
    date: date
    merchant: str
    description: str | None = None
    account_id: str
    account_name: str | None = None
    category: str | None = None
    amount: Decimal
    currency: str
    status: str

    @field_serializer("date")
    def serialize_date(self, value: date) -> str:
        return value.isoformat()

    @field_serializer("amount")
    def serialize_amount(self, value: Decimal) -> float:
        return float(value)


class PaginatedTransactions(CamelModel):
    items: list[TransactionRead]
    total: int
    page: int
    page_size: int


class TransactionImportError(BaseModel):
    row: int
    message: str


class TransactionImportResult(CamelModel):
    imported: int
    skipped_duplicates: int
    failed: int
    errors: list[TransactionImportError]
    mode: str = "append"
    removed_transactions: int = 0
    removed_accounts: int = 0
    cleared_insights: int = 0
    cleared_agent_runs: int = 0
    cleared_agent_events: int = 0


class CsvColumnMapping(BaseModel):
    date: str
    merchant: str
    amount: str
    account: str | None = None
    category: str | None = None
    description: str | None = None


class DataStatus(CamelModel):
    connected: bool
    state: str
    source_count: int
    last_import_at: str | None = None
    message: str | None = None
    ai_available: bool = False
