"""Strict field contracts. Test fixtures never enter the production selection."""

import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from functools import lru_cache

TRANSACTIONS = [
    "msno",
    "payment_method_id",
    "payment_plan_days",
    "plan_list_price",
    "actual_amount_paid",
    "is_auto_renew",
    "transaction_date",
    "membership_expire_date",
    "is_cancel",
]
MEMBERS = ["msno", "city", "bd", "gender", "registered_via", "registration_init_time"]
LABELS = ["msno", "is_churn"]


def required(kind):
    return TRANSACTIONS if kind == "transactions" else MEMBERS if kind == "members" else LABELS


@lru_cache(maxsize=8192)
def date(value):
    if not re.fullmatch(r"\d{8}", value or ""):
        raise ValueError("invalid_date")
    return datetime.strptime(value, "%Y%m%d").date()


@lru_cache(maxsize=8192)
def money(value):
    try:
        number = Decimal(value)
        if (
            not number.is_finite()
            or number != number.quantize(Decimal(".01"))
            or abs(number) >= Decimal("1e16")
        ):
            raise ValueError("invalid_money")
        return number.quantize(Decimal(".01"))
    except (InvalidOperation, TypeError):
        raise ValueError("invalid_money") from None


@lru_cache(maxsize=8192)
def integer(value):
    if value in (None, ""):
        return None
    if not re.fullmatch(r"-?\d+", value):
        raise ValueError("invalid_integer")
    n = int(value)
    if abs(n) > 2147483647:
        raise ValueError("invalid_integer")
    return n


def parse(row, kind):
    result = dict(row)
    if (
        not row.get("msno")
        or row["msno"].strip() != row["msno"]
        or any(c.isspace() for c in row["msno"])
    ):
        raise ValueError("invalid_identifier")
    if kind == "transactions":
        for field in ["transaction_date", "membership_expire_date"]:
            result[field] = date(row[field])
        for field in ["actual_amount_paid", "plan_list_price"]:
            result[field] = money(row[field])
        for field in ["payment_method_id", "payment_plan_days", "is_auto_renew", "is_cancel"]:
            result[field] = integer(row[field])
        for field in ["is_auto_renew", "is_cancel"]:
            if result[field] not in (0, 1, None):
                result[field] = None
        result["quality_flags"] = ",".join(
            k
            for k, v in {
                "negative_paid": result["actual_amount_paid"] < 0,
                "negative_list": result["plan_list_price"] < 0,
                "invalid_duration": (result["payment_plan_days"] or 0) <= 0,
                "above_list": result["actual_amount_paid"] > result["plan_list_price"],
                "zero_paid": result["actual_amount_paid"] == 0,
                "cancel": result["is_cancel"] == 1,
                "expiry_before_transaction": result["membership_expire_date"]
                < result["transaction_date"],
            }.items()
            if v
        )
    elif kind == "members":
        result["registration_init_time"] = date(row["registration_init_time"])
        for field in ["city", "bd", "registered_via"]:
            result[field] = integer(row[field])
    else:
        result["is_churn"] = integer(row["is_churn"])
        if result["is_churn"] not in (0, 1):
            raise ValueError("invalid_label")
    return result
