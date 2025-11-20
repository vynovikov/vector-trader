from datetime import datetime, timedelta
from typing import List, Tuple

from statemachine import State, StateMachine

from domain.models.candle import Candle
from domain.models.category import Category
from domain.models.decision import Decision
from domain.models.internal import Internal
from domain.models.order import Order
from domain.models.point import Point
from domain.models.segment import Segment
from domain.types.action import Action
from domain.types.direction import Direction
from domain.types.payload import Payload
from services.counter_operator.interface import CounterOperator
from services.parameters_store.interface import ParametersStore
from services.prelude_operator.interface import PreludeOperator
from services.report_operator.interface import ReportOperator
from services.repository.interface import Repository
from services.strategy_operator.interface import StrategyOperator
from services.window_operator.interface import WindowOperator


class TradeEngineFSM(StateMachine):
    def __init__(
        self,
        repository: Repository,
        strategy_operator: StrategyOperator,
        prelude_operator: PreludeOperator,
        window_operator: WindowOperator,
        counter_operator: CounterOperator,
        report_operator: ReportOperator,
        parameters_store: ParametersStore,
    ):
        self.strategy_operator = strategy_operator
        self.repository = repository
        self.window_operator = window_operator
        self.counter_operator = counter_operator
        self.parameters_store = parameters_store
        self.prelude_operator = prelude_operator
        self.report_operator = report_operator

        self.internal = Internal(
            window_size=11,
            avg_candle_len=100,
            last_id=10,
            expire_in=180,
            neighbor_limit=4,
        )
        self.last_state_id: str = "not_ready"

        super().__init__()

    # States
    not_ready = State(initial=True)
    off_market = State()

    on_market_uptrend = State()
    on_market_downtrend = State()
    off_market_cooldown = State()

    # Transitions
    initial_transmitions = not_ready.to(
        off_market, cond="window_is_full"
    ) | not_ready.to(not_ready)

    off_market_cooldown_finish_transitions = off_market_cooldown.to(
        off_market, cond="is_cooled_down"
    ) | off_market_cooldown.to(off_market_cooldown)

    off_market_trend_and_point_transitions = off_market.to(
        on_market_uptrend, cond="is_uptrend_started_bool"
    ) | off_market.to(on_market_downtrend, cond="is_downtrend_started_bool")

    on_market_trend_end_transitions = on_market_downtrend.to(
        off_market_cooldown
    ) | on_market_uptrend.to(off_market_cooldown)

    def on_enter_off_market(self):
        """
        Actions to perform when entering the ready state.
        """

        if (
            self.last_state_id == "off_market_uptrend"
            or self.last_state_id == "off_market_downtrend"
        ):
            self.repository.update_payload(
                id=self.counter_operator.last_id(),
                payload=self.parameters_store.payload(),
            )
            self.parameters_store.payload_reset()

    def on_enter_on_market_uptrend(self):
        """
        Actions to perform when entering uptrend state.
        """
        if self.internal.payload.direction == Direction.UNKNOWN:
            last_two_candles = self.window_operator.last_n_candles(n=2)
            self.prelude_operator.set(last_two_candles)

            payload = self.strategy_operator.uptrend_payload(last_two_candles)
            self.parameters_store.set_payload(payload=payload)

            order = self.strategy_operator.uptrend_order(last_two_candles)
            self.parameters_store.set_order(order=order)

    def on_enter_on_market_downtrend(self):
        """
        Actions to perform when entering downtrend state.
        """
        if self.internal.payload.direction == Direction.UNKNOWN:
            last_two_candles = self.window_operator.last_n_candles(n=2)
            self.prelude_operator.set(last_two_candles)

            payload = self.strategy_operator.downtrend_payload(last_two_candles)
            self.parameters_store.set_payload(payload=payload)

            order = self.strategy_operator.downtrend_order(last_two_candles)
            self.parameters_store.set_order(order=order)

    def on_enter_off_market_uptrend(self):
        """
        Actions to perform when entering off_market_uptrend state.
        """

        last_two_window_candles = self.window_operator.last_n_candles(n=2)
        payload = self.strategy_operator.uptrend_payload(last_two_window_candles)

        self.parameters_store.set_payload(payload=payload)

    def on_enter_off_market_downtrend(self):
        """
        Actions to perform when entering off_market_downtrend state.
        """
        last_two_window_candles = self.window_operator.last_n_candles(n=2)
        payload = self.strategy_operator.downtrend_payload(last_two_window_candles)

        self.parameters_store.set_payload(payload=payload)

    def on_enter_off_market_cooldown(self):
        """
        Actions to perform when entering off_market cooldown state.
        """

        match self.last_state_id:

            case "on_market_uptrend" | "on_market_downtrend":  # Trend is ended
                order = self.parameters_store.order()
                payload = self.parameters_store.payload()
                last_candle = self.window_operator.last_n_candles(n=1)[0]
                reason = self.strategy_operator.reason(self.parameters_store.payload())
                report = self.report_operator.report(
                    prelude=self.prelude_operator.get(),
                    candle=last_candle,
                    order=order,
                    reason=reason,
                )

                self.parameters_store.set_report(report=report)

                profit = self.strategy_operator.on_market_profit(
                    order=order, candle=last_candle
                )

                self.parameters_store.add_to_total(profit=profit / payload.risk)
                self.prelude_operator.clear()
                self.parameters_store.order_reset()
                self.parameters_store.payload_reset()
                self.counter_operator.cooldown_set()

    def window_is_full(self) -> bool:
        """
        Check if the window is full.
        """
        return (
            self.window_operator.window_len() == self.parameters_store.window_maxlen()
        )

    def is_cooled_down(self) -> bool:
        """
        Check if the cooldown period has passed.
        """
        return self.counter_operator.cooldown_dec()

    def is_uptrend_started_bool(self, is_trend_started: Tuple[bool, bool]) -> bool:
        """
        Check if uptrend has started based on the provided tuple.
        """
        return is_trend_started[0]

    def is_downtrend_started_bool(self, is_trend_started: Tuple[bool, bool]) -> bool:
        """
        Check if downtrend has started based on the provided tuple.
        """
        return is_trend_started[1]

    def handle_first(self, candle: Candle) -> Decision:
        """
        Handle a new candle and make decisions based on the current state.
        """
        self.window_operator.shift_window(candle)

        match self.current_state.id:
            case "not_ready":
                self.last_state_id = self.current_state.id
                self.send("initial_transmitions", self.window_operator.window_len())

            case "off_market":
                self.last_state_id = self.current_state.id
                is_trend_started = self.window_operator.check_trend()

                if is_trend_started[0] or is_trend_started[1]:
                    self.send(
                        "off_market_trend_and_point_transitions",
                        is_trend_started,
                    )

            case "off_market_cooldown":
                is_cooldown_passed = self.counter_operator.cooldown_dec()
                self.last_state_id = self.current_state.id
                is_trend_started = self.window_operator.check_trend()

                match True:
                    case _ if is_cooldown_passed:
                        self.send("off_market_cooldown_finish_transitions", candle)

                return Decision(
                    action=Action.WAIT,
                    sl=0,
                    tp=0,
                    percent=50,
                    report=self.parameters_store.report(),
                )

            case "on_market_uptrend" | "on_market_downtrend":
                self.last_state_id = self.current_state.id
                is_sl_triggered = self.strategy_operator.check_sl(
                    self.parameters_store.order(), candle
                )

                direction = (
                    Direction.UP
                    if self.current_state.id == "on_market_uptrend"
                    else Direction.DOWN
                )
                category = self.strategy_operator.category(
                    candle=candle, direction=direction
                )
                profit = self.strategy_operator.on_market_profit(
                    self.parameters_store.order(), candle
                )
                risk = self.parameters_store.payload().risk

                payload = Payload(
                    category=category,
                    profit=profit,
                    risk=risk,
                    sl_triggered=is_sl_triggered,
                    direction=direction,
                )
                self.parameters_store.set_sl_triggered()
                self.parameters_store.set_payload(payload=payload)

                self.send("on_market_trend_end_transitions")

                return Decision(
                    action=Action.WAIT,
                    sl=0,
                    tp=0,
                    percent=50,
                    report=self.internal.get_report(),
                )

        return self.handle_second(candle)

    def handle_second(self, candle: Candle) -> Decision:
        """
        Handle a new candle and make decisions based on the current state.
        """

        match self.current_state.id:
            case "off_market":
                self.last_state_id = self.current_state.id
                is_trend_started = self.window_operator.check_trend()

                if is_trend_started[0] or is_trend_started[1]:
                    self.send(
                        "off_market_trend_and_point_transitions",
                        is_trend_started,
                    )

            case (
                "on_market_uptrend"
                | "on_market_downtrend"
                | "off_market_cooldown"
                | "off_market_uptrend"
                | "off_market_downtrend"
            ):

                return Decision(
                    action=Action.WAIT,
                    sl=0,
                    tp=0,
                    percent=50,
                    report=self.parameters_store.report(),
                )

        return self.handle_third()

    def handle_third(self) -> Decision:

        return Decision(
            action=self.internal.direction_to_action(self.internal.point.direction),
            sl=0,
            tp=0,
            percent=50,
            report=self.parameters_store.report(),
        )
