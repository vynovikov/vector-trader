from typing import List, Tuple

from domain.models.candle import Candle
from domain.models.category import Category
from domain.models.nearest_neighbor import NearestNeighbor
from domain.models.order import Order
from domain.types.action import Action
from domain.types.direction import Direction
from domain.types.payload import Payload
from services.strategy_operator.interface import StrategyOperator


class ReversalStrategyOperator(StrategyOperator):
    def neighbors_are_ok(
        self,
        neighbors: List[NearestNeighbor],
        trend_direction: Tuple[bool, bool],
        neighbors_limit: int = 4,
    ) -> bool:
        """
        Check if point has grouped neighbors based on the provided tuple.
        """
        if not neighbors or len(neighbors) < neighbors_limit:
            return False
        category = (
            Category.BEAR
            if trend_direction[0] == True and trend_direction[1] == False
            else Category.BULL
        )

        if (
            neighbors[0].payload.category == category
            and neighbors[1].payload.category == category
            and neighbors[2].payload.category == category
        ):
            return True

        return False

    def uptrend_order(self, candles: List[Candle]) -> Order:
        order_candle = candles[-1]
        order = Order(
            action=Action.SELL,
            entry=order_candle.close,
            sl=(
                order_candle.high
                if order_candle.high > order_candle.close
                else order_candle.close + (order_candle.close - order_candle.open) / 10
            ),
            tp=float("-inf"),
        )

        return order

    def downtrend_order(self, candles: List[Candle]) -> Order:
        order_candle = candles[-1]
        order = Order(
            action=Action.BUY,
            entry=order_candle.close,
            sl=(
                order_candle.low
                if order_candle.low < order_candle.close
                else order_candle.close - (order_candle.open - order_candle.close) / 10
            ),
            tp=float("inf"),
        )

        return order

    def uptrend_payload(self, candles: List[Candle]) -> Payload:
        last_candle = candles[-1]
        payload = Payload(
            category=Category.NONE,
            profit=0,
            risk=(
                last_candle.high - last_candle.close
                if last_candle.high != last_candle.close
                else (last_candle.close - last_candle.open) / 10
            ),
        )

        return payload

    def downtrend_payload(self, candles: List[Candle]) -> Payload:
        last_candle = candles[-1]
        payload = Payload(
            category=Category.NONE,
            profit=0,
            risk=(
                last_candle.close - last_candle.low
                if last_candle.low != last_candle.close
                else (last_candle.open - last_candle.close) / 10
            ),
        )

        return payload

    def on_market_profit(self, order: Order, candle: Candle) -> float:
        match order.action:
            case Action.BUY if candle.low < order.sl:
                return order.sl - order.entry
            case Action.BUY if candle.close > order.entry:
                return candle.close - order.entry
            case Action.SELL if candle.high > order.sl:
                return order.entry - order.sl
            case Action.SELL if candle.close < order.sl:
                return order.entry - candle.close
            case _:
                return 0.0

    def off_market_profit(self, candle: Candle, direction: Direction) -> float:
        match direction:
            case Direction.UP:
                return candle.open - candle.close
            case Direction.DOWN:
                return candle.close - candle.open
            case _:
                return 0.0

    def risk(self, candles: List[Candle], direction: Direction) -> float:
        risk: float = 0.0

        match direction:
            case Direction.UP:
                risk = candles[-1].close - candles[-1].low
            case Direction.DOWN:
                risk = candles[-1].high - candles[-1].close

        return risk

    def profit_risk_ratio(self, profit: float, risk: float) -> float:
        if risk == 0:
            return 500

        return 100 * profit / risk

    def check_sl(self, order: Order, candle: Candle) -> bool:
        match order.action:
            case Action.BUY:
                return candle.low <= order.sl
            case Action.SELL:
                return candle.high >= order.sl
            case _:
                return False

    def reason(self, payload: Payload) -> str:
        match payload.category:
            case Category.BULL if payload.profit > 0:
                return "Downtrend + reversal candle ended with profit"
            case Category.BULL if payload.profit <= 0:
                return "Downtrend + reversal candle ended with loss"
            case Category.BEAR if payload.profit > 0:
                return "Uptrend + reversal candle ended with profit"
            case Category.BEAR if payload.profit <= 0:
                return "Uptrend + reversal candle ended with loss"
            case Category.WISHFUL if (
                payload.direction == Direction.UP and payload.sl_triggered == True
            ):
                return "Downtrend + reversal candle SL"
            case Category.WISHFUL if (
                payload.direction == Direction.DOWN and payload.sl_triggered == True
            ):
                return "Downtrend + reversal candle SL"
            case Category.WISHFUL if (
                payload.direction == Direction.UP and payload.sl_triggered == False
            ):
                return "Uptrend + continual candle loss"
            case Category.WISHFUL if (
                payload.direction == Direction.DOWN and payload.sl_triggered == False
            ):
                return "Downtrend + continual candle loss"
            case _:
                return "Reason is not set"

    def category(self, candle: Candle, direction: Direction) -> Category:
        match direction:
            case Direction.UP:
                if candle.close < candle.open:
                    return Category.BEAR
            case Direction.DOWN:
                if candle.close > candle.open:
                    return Category.BULL

        return Category.WISHFUL
