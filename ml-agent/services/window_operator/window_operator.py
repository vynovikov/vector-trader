from collections import deque
from datetime import timedelta
from typing import List, Tuple

from domain.models.candle import Candle
from domain.models.category import Category
from domain.models.segment import Segment
from domain.models.trade_params import TradeParams
from services.window_operator.interface import WindowOperator


class WindowOperatorImpl(WindowOperator):
    def __init__(
        self,
        maxlen_window: int = 11,
        ttl_days: int = 180,
    ) -> None:
        self.window = deque(maxlen=maxlen_window)
        self.trend: List[Candle] = []
        self.pre: List[Candle] = []

        self.maxlen_window = maxlen_window
        self.ttl_days = ttl_days

    def shift_window(self, candle: Candle):
        self.window.append(candle)

    def window_len(self) -> int:
        return len(self.window)

    def window_maxlen(self) -> int:
        return self.maxlen_window

    def check_trend(self) -> Tuple[bool, bool]:
        """
        Check for trend patterns in candles.
        """

        is_uptrend_started = self.is_uptrend_started(list(self.window)[-2:])
        is_downtrend_started = self.is_downtrend_started(list(self.window)[-2:])
        return is_uptrend_started, is_downtrend_started

    def add_to_trend(self, candle: Candle):
        self.trend.append(candle)

    def add_to_pre(self, candle: Candle):
        self.pre.append(candle)

    def is_uptrend_started(self, candles: List[Candle]) -> bool:
        """
        Check if an uptrend has started based on the last three candles.
        """
        if len(candles) < 2:
            return False

        return (
            candles[-2].close > candles[-2].open
            and candles[-1].close > candles[-1].open
            and candles[-1].high > candles[-2].high
        )

    def is_downtrend_started(self, candles: List[Candle]) -> bool:
        """
        Check if a downtrend has started based on the last three candles.
        """
        if len(candles) < 2:
            return False

        return (
            candles[-2].close < candles[-2].open
            and candles[-1].close < candles[-1].open
            and candles[-1].low < candles[-2].low
        )

    def last_two_candles(self) -> List[Candle]:
        candles = list(self.window)[-2:]

        return candles

    def last_n_candles(self, n: int) -> List[Candle]:
        if n <= 0:
            return []

        if n > self.window_len():
            n = self.window_len()

        candles = list(self.window)[-n:]

        return candles

    def last_candle(self) -> Candle:
        candle = list(self.window)[-1]

        return candle
