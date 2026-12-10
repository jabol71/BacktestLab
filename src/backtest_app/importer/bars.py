from collections.abc import Callable
from datetime import datetime
from decimal import Decimal

Bar = tuple[datetime, Decimal, Decimal, Decimal, Decimal, Decimal]   # (ts UTC, open, high, low, close, volume)
Fetcher = Callable[[str, str, datetime, datetime], list[Bar]]        # (ticker, timeframe_code, start, end) -> świece