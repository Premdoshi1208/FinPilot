from datetime import date
from decimal import Decimal

from pydantic import ConfigDict, field_serializer
from pydantic.alias_generators import to_camel

from app.schemas.transaction import CamelModel


class AccountRead(CamelModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
        ser_json_by_alias=True,
    )

    id: str
    name: str
    type: str
    institution: str | None = None
    currency: str
    current_balance: Decimal | None = None
    available_balance: Decimal | None = None
    balance_as_of: date | None = None

    @field_serializer("current_balance", "available_balance")
    def serialize_balance(self, value: Decimal | None) -> float | None:
        if value is None:
            return None
        return float(value)

    @field_serializer("balance_as_of")
    def serialize_as_of(self, value: date | None) -> str | None:
        return value.isoformat() if value is not None else None


class AccountBalanceUpdate(CamelModel):
    current_balance: Decimal | None = None
    available_balance: Decimal | None = None
    balance_as_of: date | None = None
