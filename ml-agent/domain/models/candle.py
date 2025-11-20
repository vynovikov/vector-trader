from datetime import datetime
from typing import NamedTuple


class Candle(NamedTuple):
    high: float = 0.0
    low: float = 0.0
    open: float = 0.0
    close: float = 0.0
    volume: float = 0.0
    ma_50: float = 0.0
    ma_200: float = 0.0
    close_time: datetime = datetime.min
    is_sl_triggered: bool = False
