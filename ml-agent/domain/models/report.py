from typing import NamedTuple

from domain.models.candle import Candle
from domain.models.order import Order


class Report(NamedTuple):
    prelude: list[Candle] = []
    candle: Candle = Candle()
    order: Order = Order()
    reason: str = ""
