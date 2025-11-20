from abc import ABC, abstractmethod
from typing import List

from domain.models.candle import Candle
from domain.models.category import Category
from domain.models.segment import Segment


class VectorOperator(ABC):
    @abstractmethod
    def segment(
        self, candles: List[Candle], category: Category, risk: float, vector_ttl: int
    ) -> Segment: ...
