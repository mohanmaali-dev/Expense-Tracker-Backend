from decimal import ROUND_DOWN, Decimal

from app.core.exceptions import AppError
from app.modules.expenses.schemas import ExpenseWrite, SplitType

CENT = Decimal("0.01")


def calculate(data: ExpenseWrite) -> list[tuple[object, Decimal]]:
    user_ids = [split.user_id for split in data.splits]
    if len(user_ids) != len(set(user_ids)):
        raise AppError(422, "A participant can appear only once")

    if data.split_type == SplitType.EQUAL:
        if any(split.value is not None for split in data.splits):
            raise AppError(422, "Equal splits must not include values")
        base = (data.amount / len(data.splits)).quantize(CENT, rounding=ROUND_DOWN)
        remainder = int((data.amount - base * len(data.splits)) / CENT)
        return [
            (split.user_id, base + (CENT if index < remainder else Decimal("0.00")))
            for index, split in enumerate(data.splits)
        ]

    if any(split.value is None for split in data.splits):
        raise AppError(422, f"{data.split_type} splits require values")

    values = [split.value for split in data.splits]
    if data.split_type == SplitType.EXACT:
        amounts = [value.quantize(CENT) for value in values]
        if sum(amounts, Decimal("0.00")) != data.amount:
            raise AppError(422, "Exact split values must total the expense")
        return list(zip(user_ids, amounts, strict=True))

    if sum(values, Decimal("0.00")) != Decimal("100"):
        raise AppError(422, "Percentage split values must total 100")
    raw = [data.amount * value / Decimal("100") for value in values]
    amounts = [value.quantize(CENT, rounding=ROUND_DOWN) for value in raw]
    remainder = int((data.amount - sum(amounts, Decimal("0.00"))) / CENT)
    order = sorted(range(len(raw)), key=lambda index: raw[index] - amounts[index], reverse=True)
    for index in order[:remainder]:
        amounts[index] += CENT
    return list(zip(user_ids, amounts, strict=True))
