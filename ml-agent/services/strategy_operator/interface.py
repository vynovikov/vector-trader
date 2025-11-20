from abc import ABC, abstractmethod
from typing import List, Tuple

from domain.models.candle import Candle
from domain.models.category import Category
from domain.models.nearest_neighbor import NearestNeighbor
from domain.models.order import Order
from domain.types.direction import Direction
from domain.types.payload import Payload


class StrategyOperator(ABC):
    @abstractmethod
    def neighbors_are_ok(
        self,
        neighbors: List[NearestNeighbor],
        trend_direction: Tuple[bool, bool],
        neighbors_limit: int = 4,
    ) -> bool: ...

    @abstractmethod
    def uptrend_order(self, candles: List[Candle]) -> Order: ...

    @abstractmethod
    def downtrend_order(self, candles: List[Candle]) -> Order: ...

    @abstractmethod
    def uptrend_payload(self, candles: List[Candle]) -> Payload: ...

    @abstractmethod
    def downtrend_payload(self, candles: List[Candle]) -> Payload: ...

    @abstractmethod
    def on_market_profit(self, order: Order, candle: Candle) -> float: ...

    @abstractmethod
    def off_market_profit(self, candle: Candle, direction: Direction) -> float: ...

    @abstractmethod
    def risk(self, candles: List[Candle], direction: Direction) -> float: ...

    @abstractmethod
    def profit_risk_ratio(self, profit: float, risk: float) -> float: ...

    @abstractmethod
    def check_sl(self, order: Order, candle: Candle) -> bool: ...

    @abstractmethod
    def reason(self, payload: Payload) -> str: ...

    @abstractmethod
    def category(self, candle: Candle, direction: Direction) -> Category: ...
