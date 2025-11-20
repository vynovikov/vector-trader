from domain.models.order import Order
from domain.models.report import Report
from domain.types.payload import Payload
from services.parameters_store.interface import ParametersStore


class ParametersStoreImpl(ParametersStore):
    def __init__(
        self,
        prelude_len: int,
        neighbor_limit: int,
        vector_ttl: int,
        window_len: int,
    ) -> None:
        self.prelude_len = prelude_len
        self.neighbors_limit = neighbor_limit
        self.ttl_vector = vector_ttl
        self.window_len = window_len
        self.payload_value = Payload()
        self.order_value = Order()
        self.report_value = Report()

        self.total_value: float = 0.0
        self.sl_triggered: bool = False

    def neighbor_limit(self) -> int:
        return self.neighbors_limit

    def vector_ttl(self) -> int:
        return self.ttl_vector

    def set_payload(self, payload: Payload) -> None:
        self.payload_value = payload

    def payload(self) -> Payload:
        return self.payload_value

    def set_order(self, order: Order) -> None:
        self.order_value = order

    def order(self) -> Order:
        return self.order_value

    def total(self) -> float:
        return self.total_value

    def add_to_total(self, profit: float) -> None:
        self.total_value += profit

    def set_sl_triggered(self) -> None:
        self.sl_triggered = True

    def is_sl_triggered(self) -> bool:
        return self.sl_triggered

    def order_reset(self) -> None:
        self.order_value = Order()

    def payload_reset(self) -> None:
        self.payload_value = Payload()

    def set_report(self, report: Report) -> None:
        self.report_value = report

    def report(self) -> Report:
        return self.report_value

    def clear_report(self) -> None:
        self.report_value = Report()

    def pre_len(self) -> int:
        return self.prelude_len

    def window_maxlen(self) -> int:
        return self.window_len
