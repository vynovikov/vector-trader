from abc import ABC, abstractmethod
from typing import List, Tuple

from domain.models.candle import Candle
from domain.models.category import Category
from domain.models.segment import Segment


class WindowOperator(ABC):
    @abstractmethod
    def shift_window(self, candle: Candle): ...

    @abstractmethod
    def window_len(self) -> int: ...

    @abstractmethod
    def check_trend(self) -> Tuple[bool, bool]: ...

    @abstractmethod
    def last_n_candles(self, n: int) -> List[Candle]: ...
