from abc import ABC, abstractmethod
from typing import List

from domain.models.candle import Candle
from domain.models.order import Order
from domain.models.report import Report


class ReportOperator(ABC):
    @abstractmethod
    def report(
        self, prelude: List[Candle], candle: Candle, order: Order, reason: str
    ) -> Report: ...
