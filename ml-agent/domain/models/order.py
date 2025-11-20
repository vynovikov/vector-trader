from typing import NamedTuple

from domain.types.action import Action


class Order(NamedTuple):
    action: Action = Action.NONE
    entry: float = 0.0
    sl: float = 0.0
    tp: float = 0.0
