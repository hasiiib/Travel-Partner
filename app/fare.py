"""Deterministic BDT fare-share calculations; monetary values are integer paisa."""
from decimal import Decimal, ROUND_HALF_UP

def calculate_fare_shares(total_fare_paisa: int, owner_share_percent, passenger_count: int):
    if isinstance(total_fare_paisa, bool) or not isinstance(total_fare_paisa, int) or total_fare_paisa <= 0:
        raise ValueError("Paid fare must be a positive integer number of paisa.")
    if isinstance(passenger_count, bool) or not isinstance(passenger_count, int) or passenger_count < 1:
        raise ValueError("At least one passenger is required for a fare split.")
    try:
        percent = Decimal(str(owner_share_percent))
    except Exception as exc:
        raise ValueError("Owner share must be between 0 and 100%.") from exc
    if not percent.is_finite() or not Decimal("0") <= percent <= Decimal("100"):
        raise ValueError("Owner share must be between 0 and 100%.")
    owner = int((Decimal(total_fare_paisa) * percent / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    each, remainder = divmod(total_fare_paisa - owner, passenger_count)
    passengers = [each + (1 if i >= passenger_count - remainder else 0) for i in range(passenger_count)]
    assert owner + sum(passengers) == total_fare_paisa
    return {"owner_paisa": owner, "passenger_paisa": passengers}
