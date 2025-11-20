from typing import List

from domain.models.candle import Candle
from services.prelude_operator.interface import PreludeOperator


class PreludeOperatorImpl(PreludeOperator):
    def __init__(
        self,
    ) -> None:
        self.prelude_candles: List[Candle] = []

    def set(self, candles: List[Candle]) -> None:
        self.prelude_candles = candles

    def get(self) -> List[Candle]:
        return list(self.prelude_candles)

    def clear(self) -> None:
        self.prelude_candles = []
