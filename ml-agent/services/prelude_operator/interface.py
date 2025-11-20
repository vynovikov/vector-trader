from abc import ABC, abstractmethod
from typing import List

from domain.models.candle import Candle


class PreludeOperator(ABC):
    @abstractmethod
    def set(self, candles: List[Candle]) -> None: ...

    @abstractmethod
    def get(self) -> List[Candle]: ...

    @abstractmethod
    def clear(self) -> None: ...
