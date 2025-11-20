from typing import NamedTuple

from domain.models.report import Report
from domain.types.action import Action


class Decision(NamedTuple):
    action: Action
    sl: float
    tp: float
    percent: int
    report: Report
