from __future__ import annotations

from decimal import Decimal, InvalidOperation


class ValidationError(ValueError):
    def __init__(self, errors: dict[str, str]):
        super().__init__("invalid input")
        self.errors = errors


def parse_item(data) -> dict:
    """Validate item input from a form or a JSON body; return clean values."""
    errors: dict[str, str] = {}
    clean: dict = {}

    name = str(data.get("name") or "").strip()
    if not name:
        errors["name"] = "required"
    elif len(name) > 200:
        errors["name"] = "max 200 characters"
    clean["name"] = name

    sku = str(data.get("sku") or "").strip().upper()
    if not sku:
        errors["sku"] = "required"
    elif len(sku) > 64:
        errors["sku"] = "max 64 characters"
    clean["sku"] = sku

    try:
        quantity = int(data.get("quantity", 0))
        if quantity < 0:
            errors["quantity"] = "must be >= 0"
        clean["quantity"] = quantity
    except (TypeError, ValueError):
        errors["quantity"] = "must be a whole number"

    try:
        price = Decimal(str(data.get("price"))).quantize(Decimal("0.01"))
        if price < 0:
            errors["price"] = "must be >= 0"
        clean["price"] = price
    except (InvalidOperation, ValueError):
        errors["price"] = "must be a number"

    if errors:
        raise ValidationError(errors)
    return clean


def parse_delta(data) -> int:
    delta = data.get("delta") if isinstance(data, dict) else None
    if isinstance(delta, bool) or not isinstance(delta, int):
        raise ValidationError({"delta": "must be an integer"})
    return delta
