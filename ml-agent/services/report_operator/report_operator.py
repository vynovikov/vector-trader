from typing import List

from domain.models.candle import Candle
from domain.models.order import Order
from domain.models.report import Report
from services.report_operator.interface import ReportOperator


class ReportOperatorImpl(ReportOperator):
    def report(
        self, prelude: List[Candle], candle: Candle, order: Order, reason: str
    ) -> Report:
        report = Report(prelude=prelude, candle=candle, order=order, reason=reason)

        return report
