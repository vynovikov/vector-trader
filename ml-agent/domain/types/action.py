from enum import Enum


class Action(Enum):
    NONE = "none"
    WAIT = "wait"
    BUY = "buy"
    SELL = "sell"
    CLOSE = "close"
    MONITOR = "monitor"
