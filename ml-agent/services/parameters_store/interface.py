from abc import ABC, abstractmethod

from domain.models.order import Order
from domain.models.report import Report
from domain.types.payload import Payload


class ParametersStore(ABC):
    @abstractmethod
    def neighbor_limit(self) -> int: ...

    @abstractmethod
    def vector_ttl(self) -> int: ...

    @abstractmethod
    def set_payload(self, payload: Payload) -> None: ...

    @abstractmethod
    def payload(self) -> Payload: ...

    @abstractmethod
    def set_order(self, order: Order) -> None: ...

    @abstractmethod
    def order(self) -> Order: ...

    @abstractmethod
    def total(self) -> float: ...

    @abstractmethod
    def add_to_total(self, profit: float) -> None: ...

    @abstractmethod
    def is_sl_triggered(self) -> bool: ...

    @abstractmethod
    def set_sl_triggered(self) -> None: ...

    @abstractmethod
    def order_reset(self) -> None: ...

    @abstractmethod
    def payload_reset(self) -> None: ...

    @abstractmethod
    def set_report(self, report: Report) -> None: ...

    @abstractmethod
    def report(self) -> Report: ...

    @abstractmethod
    def clear_report(self) -> None: ...

    @abstractmethod
    def pre_len(self) -> int: ...

    @abstractmethod
    def window_maxlen(self) -> int: ...
