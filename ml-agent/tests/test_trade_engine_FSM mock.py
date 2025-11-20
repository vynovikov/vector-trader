# tests/test_trade_engine_fsm_flexmock_fn.py
from datetime import datetime
from typing import Any, Dict, List, cast

import pytest
from flexmock import flexmock

from domain.models.candle import Candle
from domain.models.category import Category
from domain.models.nearest_neighbor import NearestNeighbor
from domain.models.order import Order
from domain.models.segment import Segment
from domain.types.action import Action
from domain.types.payload import Payload
from services.counter_operator.counter_operator import CounterOperatorImpl
from services.parameters_store.parameters_store import ParametersStoreImpl
from services.plotter.plotter import Plotter
from services.prelude_operator.prelude_operator import PreludeOperatorImpl
from services.report_operator.report_operator import ReportOperatorImpl
from services.repository.interface import Repository
from services.strategy_operator.reversal_strategy_operator import (
    ReversalStrategyOperator,
)
from services.trade_engine import TradeEngineFSM
from services.window_operator.window_operator import WindowOperatorImpl

handle_test_cases: List[Dict[str, Any]] = [
    {
        "name": "0. Not_ready -> not_ready",
        "last_id": 10,
        "neighbor_limit": 4,
        "initial_candles": [
            Candle(high=97, low=93, open=96, close=94, volume=1000),
            Candle(high=96.5, low=94, open=95, close=96, volume=1000),
            Candle(high=97, low=93, open=96, close=94, volume=1000),
            Candle(high=96.5, low=94, open=95, close=96, volume=1000),
        ],
        "candle": Candle(high=97, low=93, open=96, close=94, volume=1000),
        "expected_states": ["not_ready"],
        "expected_cooldown_counter": 0,
        "expected_prelude": [],
        "expected_order": Order(action=Action.NONE, entry=0, sl=0, tp=0),
        "expected_payload": Payload(),
        "expected_total": 0.0,
    },
    {
        "name": "1. Not_ready -> off_market",
        "last_id": 10,
        "neighbor_limit": 4,
        "initial_candles": [
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1000),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1000),
            Candle(high=100.3, low=100.2, open=100.45, close=100.48, volume=1000),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1000),
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1000),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1000),
            Candle(high=100.6, low=100.5, open=100.58, close=100.55, volume=1000),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1000),
            Candle(high=100.6, low=100.4, open=100.58, close=100.48, volume=1000),
            Candle(high=100.7, low=100.4, open=100.48, close=100.65, volume=1000),
        ],
        "candle": Candle(high=100.7, low=100.5, open=100.65, close=100.55, volume=1000),
        "expected_states": ["not_ready", "off_market"],
        "expected_cooldown_counter": 0,
        "expected_prelude": [],
        "expected_order": Order(action=Action.NONE, entry=0, sl=0, tp=0),
        "expected_payload": Payload(),
        "expected_total": 0.0,
    },
    {
        "name": "2. Not_ready -> on_market_uptrend. Candles continue uptrend. SL is triggered",
        "last_id": 10,
        "neighbor_limit": 4,
        "initial_candles": [
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1000),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1001),
            Candle(high=100.6, low=100.2, open=100.45, close=100.48, volume=1002),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1003),
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1004),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1005),
            Candle(high=100.7, low=100.6, open=100.45, close=100.48, volume=1006),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1007),
            Candle(high=100.7, low=100.5, open=100.58, close=100.68, volume=1008),
            Candle(
                high=100.8,
                low=100.6,
                open=100.68,
                close=100.78,
                volume=1009,
                close_time=datetime(2025, 1, 1, 0, 0),
            ),
            Candle(
                high=100.9,
                low=100.7,
                open=100.78,
                close=100.85,
                volume=1010,
                close_time=datetime(2025, 1, 1, 0, 5),
            ),
            Candle(
                high=101,
                low=100.8,
                open=100.85,
                close=100.95,
                volume=1011,
                close_time=datetime(2025, 1, 1, 0, 10),
            ),
        ],
        "candle": Candle(high=101.4, low=100.9, open=100.95, close=101.2, volume=1012),
        "expectations": [
            lambda repo: repo.should_receive("upsert")
            .with_args(id=11, segment=Segment)
            .and_return(None)
            .times(1),
            lambda repo: repo.should_receive("neighbors")
            .with_args(id=11, limit=4)
            .and_return(
                [
                    NearestNeighbor(
                        id=7,
                        payload=Payload(
                            category=Category.BEAR,
                            profit=20,
                            risk=10,
                            profit_risk_ratio=200,
                        ),
                    ),
                    NearestNeighbor(
                        id=8,
                        payload=Payload(
                            category=Category.BEAR,
                            profit=25,
                            risk=10,
                            profit_risk_ratio=250,
                        ),
                    ),
                    NearestNeighbor(
                        id=9,
                        payload=Payload(
                            category=Category.BEAR,
                            profit=5,
                            risk=10,
                            profit_risk_ratio=50,
                        ),
                    ),
                    NearestNeighbor(
                        id=10,
                        payload=Payload(
                            category=Category.BULL,
                            profit=-5,
                            risk=5,
                            profit_risk_ratio=-100,
                        ),
                    ),
                ]
            )
            .times(1),
        ],
        "expected_states": [
            "not_ready",
            "on_market_uptrend",
            "off_market_cooldown",
            "off_market_uptrend",
        ],
        "expected_cooldown_counter": 3,
        "expected_prelude": [],
        "expected_order": Order(action=Action.NONE, entry=0, sl=0, tp=0),
        "expected_payload": Payload(
            category=Category.NONE, profit=0, risk=0.2, profit_risk_ratio=0
        ),
        "expected_total": -0.05,
    },
    {
        "name": "3. Not_ready -> on_market_uptrend. Candles continue uptrend. SL is not triggered",
        "last_id": 10,
        "neighbor_limit": 4,
        "initial_candles": [
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1000),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1001),
            Candle(high=100.6, low=100.2, open=100.45, close=100.48, volume=1002),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1003),
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1004),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1005),
            Candle(high=100.7, low=100.6, open=100.45, close=100.48, volume=1006),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1007),
            Candle(high=100.7, low=100.5, open=100.58, close=100.68, volume=1008),
            Candle(
                high=100.8,
                low=100.6,
                open=100.68,
                close=100.78,
                volume=1009,
                close_time=datetime(2025, 1, 1, 0, 0),
            ),
            Candle(
                high=100.98,
                low=100.7,
                open=100.78,
                close=100.85,
                volume=1010,
                close_time=datetime(2025, 1, 1, 0, 5),
            ),
            Candle(
                high=100.97,
                low=100.8,
                open=100.85,
                close=100.95,
                volume=1011,
                close_time=datetime(2025, 1, 1, 0, 10),
            ),
        ],
        "candle": Candle(high=101.4, low=100.9, open=100.95, close=101.2, volume=1012),
        "expectations": [
            lambda repo: repo.should_receive("upsert")
            .with_args(id=11, segment=Segment)
            .and_return(None)
            .times(1),
            lambda repo: repo.should_receive("neighbors")
            .with_args(id=11, limit=4)
            .and_return(
                [
                    NearestNeighbor(
                        id=7,
                        payload=Payload(
                            category=Category.BEAR,
                            profit=20,
                            risk=10,
                            profit_risk_ratio=200,
                        ),
                    ),
                    NearestNeighbor(
                        id=8,
                        payload=Payload(
                            category=Category.BEAR,
                            profit=25,
                            risk=10,
                            profit_risk_ratio=250,
                        ),
                    ),
                    NearestNeighbor(
                        id=9,
                        payload=Payload(
                            category=Category.BEAR,
                            profit=5,
                            risk=10,
                            profit_risk_ratio=50,
                        ),
                    ),
                    NearestNeighbor(
                        id=10,
                        payload=Payload(
                            category=Category.BULL,
                            profit=-5,
                            risk=5,
                            profit_risk_ratio=-100,
                        ),
                    ),
                ]
            )
            .times(1),
        ],
        "expected_states": [
            "not_ready",
            "on_market_uptrend",
            "off_market_cooldown",
            "off_market_uptrend",
        ],
        "expected_cooldown_counter": 3,
        "expected_prelude": [],
        "expected_order": Order(action=Action.NONE, entry=0, sl=0, tp=0),
        "expected_payload": Payload(
            category=Category.NONE, profit=0, risk=0.2, profit_risk_ratio=0
        ),
        "expected_total": -0.05,
    },
    {
        "name": "3. Not_ready -> on_market_uptrend. Reversal candle. SL is not triggered",
        "last_id": 10,
        "neighbor_limit": 4,
        "initial_candles": [
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1000),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1001),
            Candle(high=100.6, low=100.2, open=100.45, close=100.48, volume=1002),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1003),
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1004),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1005),
            Candle(high=100.7, low=100.6, open=100.45, close=100.48, volume=1006),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1007),
            Candle(high=100.7, low=100.5, open=100.58, close=100.68, volume=1008),
            Candle(
                high=100.8,
                low=100.6,
                open=100.68,
                close=100.78,
                volume=1009,
                close_time=datetime(2025, 1, 1, 0, 0),
            ),
            Candle(
                high=100.9,
                low=100.7,
                open=100.78,
                close=100.85,
                volume=1010,
                close_time=datetime(2025, 1, 1, 0, 5),
            ),
            Candle(
                high=100.89,
                low=100.6,
                open=100.85,
                close=100.7,
                volume=1011,
                close_time=datetime(2025, 1, 1, 0, 10),
            ),
        ],
        "candle": Candle(high=101.4, low=100.9, open=100.95, close=101.2, volume=1012),
        "expectations": [
            lambda repo: repo.should_receive("upsert")
            .with_args(id=11, segment=Segment)
            .and_return(None)
            .times(1),
            lambda repo: repo.should_receive("neighbors")
            .with_args(id=11, limit=4)
            .and_return(
                [
                    NearestNeighbor(
                        id=7,
                        payload=Payload(
                            category=Category.BEAR,
                            profit=20,
                            risk=10,
                            profit_risk_ratio=200,
                        ),
                    ),
                    NearestNeighbor(
                        id=8,
                        payload=Payload(
                            category=Category.BEAR,
                            profit=25,
                            risk=10,
                            profit_risk_ratio=250,
                        ),
                    ),
                    NearestNeighbor(
                        id=9,
                        payload=Payload(
                            category=Category.BEAR,
                            profit=5,
                            risk=10,
                            profit_risk_ratio=50,
                        ),
                    ),
                    NearestNeighbor(
                        id=10,
                        payload=Payload(
                            category=Category.BULL,
                            profit=-5,
                            risk=5,
                            profit_risk_ratio=-100,
                        ),
                    ),
                ]
            )
            .times(1),
        ],
        "expected_states": ["not_ready", "on_market_uptrend", "off_market_cooldown"],
        "expected_cooldown_counter": 3,
        "expected_prelude": [],
        "expected_order": Order(action=Action.NONE, entry=0, sl=0, tp=0),
        "expected_payload": Payload(
            category=Category.NONE, profit=0, risk=0, profit_risk_ratio=0
        ),
        "expected_total": 0.15,
    },
    {
        "name": "4. Not_ready -> on_market_uptrend. Reversal candle. SL is triggered",
        "last_id": 10,
        "neighbor_limit": 4,
        "initial_candles": [
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1000),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1001),
            Candle(high=100.6, low=100.2, open=100.45, close=100.48, volume=1002),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1003),
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1004),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1005),
            Candle(high=100.7, low=100.6, open=100.45, close=100.48, volume=1006),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1007),
            Candle(high=100.7, low=100.5, open=100.58, close=100.68, volume=1008),
            Candle(
                high=100.8,
                low=100.6,
                open=100.68,
                close=100.78,
                volume=1009,
                close_time=datetime(2025, 1, 1, 0, 0),
            ),
            Candle(
                high=100.9,
                low=100.7,
                open=100.78,
                close=100.85,
                volume=1010,
                close_time=datetime(2025, 1, 1, 0, 5),
            ),
            Candle(
                high=100.95,
                low=100.6,
                open=100.85,
                close=100.7,
                volume=1011,
                close_time=datetime(2025, 1, 1, 0, 10),
            ),
        ],
        "candle": Candle(high=101.4, low=100.9, open=100.95, close=101.2, volume=1012),
        "expectations": [
            lambda repo: repo.should_receive("upsert")
            .with_args(id=11, segment=Segment)
            .and_return(None)
            .times(1),
            lambda repo: repo.should_receive("neighbors")
            .with_args(id=11, limit=4)
            .and_return(
                [
                    NearestNeighbor(
                        id=7,
                        payload=Payload(
                            category=Category.BEAR,
                            profit=20,
                            risk=10,
                            profit_risk_ratio=200,
                        ),
                    ),
                    NearestNeighbor(
                        id=8,
                        payload=Payload(
                            category=Category.BEAR,
                            profit=25,
                            risk=10,
                            profit_risk_ratio=250,
                        ),
                    ),
                    NearestNeighbor(
                        id=9,
                        payload=Payload(
                            category=Category.BEAR,
                            profit=5,
                            risk=10,
                            profit_risk_ratio=50,
                        ),
                    ),
                    NearestNeighbor(
                        id=10,
                        payload=Payload(
                            category=Category.BULL,
                            profit=-5,
                            risk=5,
                            profit_risk_ratio=-100,
                        ),
                    ),
                ]
            )
            .times(1),
        ],
        "expected_states": ["not_ready", "on_market_uptrend", "off_market_cooldown"],
        "expected_cooldown_counter": 3,
        "expected_prelude": [],
        "expected_order": Order(action=Action.NONE, entry=0, sl=0, tp=0),
        "expected_payload": Payload(
            category=Category.NONE, profit=0, risk=0, profit_risk_ratio=0
        ),
        "expected_total": -0.05,
    },
    {
        "name": "5. Not_ready -> on_market_downtrend. Candles continue downtrend",
        "last_id": 10,
        "neighbor_limit": 4,
        "initial_candles": [
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1000),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1001),
            Candle(high=100.6, low=100.2, open=100.45, close=100.48, volume=1002),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1003),
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1004),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1005),
            Candle(high=100.7, low=100.6, open=100.45, close=100.48, volume=1006),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1007),
            Candle(high=100.7, low=100.5, open=100.58, close=100.68, volume=1008),
            Candle(
                high=100.7,
                low=100.5,
                open=100.68,
                close=100.58,
                volume=1009,
                close_time=datetime(2025, 1, 1, 0, 0),
            ),
            Candle(
                high=100.6,
                low=100.4,
                open=100.58,
                close=100.48,
                volume=1010,
                close_time=datetime(2025, 1, 1, 0, 5),
            ),
            Candle(
                high=100.5,
                low=100.3,
                open=100.48,
                close=100.38,
                volume=1011,
                close_time=datetime(2025, 1, 1, 0, 10),
            ),
        ],
        "candle": Candle(high=101.4, low=100.2, open=100.38, close=100.28, volume=1012),
        "expectations": [
            lambda repo: repo.should_receive("upsert")
            .with_args(id=11, segment=Segment)
            .and_return(None)
            .times(1),
            lambda repo: repo.should_receive("neighbors")
            .with_args(id=11, limit=4)
            .and_return(
                [
                    NearestNeighbor(
                        id=7,
                        payload=Payload(
                            category=Category.BULL,
                            profit=20,
                            risk=10,
                            profit_risk_ratio=200,
                        ),
                    ),
                    NearestNeighbor(
                        id=8,
                        payload=Payload(
                            category=Category.BULL,
                            profit=25,
                            risk=10,
                            profit_risk_ratio=250,
                        ),
                    ),
                    NearestNeighbor(
                        id=9,
                        payload=Payload(
                            category=Category.BULL,
                            profit=5,
                            risk=10,
                            profit_risk_ratio=50,
                        ),
                    ),
                    NearestNeighbor(
                        id=10,
                        payload=Payload(
                            category=Category.WISHFUL,
                            profit=-5,
                            risk=5,
                            profit_risk_ratio=-100,
                        ),
                    ),
                ]
            )
            .times(1),
        ],
        "expected_states": [
            "not_ready",
            "on_market_downtrend",
            "off_market_cooldown",
            "off_market_downtrend",
        ],
        "expected_cooldown_counter": 3,
        "expected_prelude": [],
        "expected_order": Order(action=Action.NONE, entry=0, sl=0, tp=0),
        "expected_payload": Payload(
            category=Category.NONE, profit=0, risk=0.08, profit_risk_ratio=0
        ),
        "expected_total": -0.08,
    },
    {
        "name": "6. Not_ready -> on_market_downtrend. Reversal candle. SL is not triggered",
        "last_id": 10,
        "neighbor_limit": 4,
        "initial_candles": [
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1000),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1001),
            Candle(high=100.6, low=100.2, open=100.45, close=100.48, volume=1002),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1003),
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1004),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1005),
            Candle(high=100.7, low=100.6, open=100.45, close=100.48, volume=1006),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1007),
            Candle(high=100.7, low=100.5, open=100.58, close=100.68, volume=1008),
            Candle(
                high=100.7,
                low=100.5,
                open=100.68,
                close=100.58,
                volume=1009,
                close_time=datetime(2025, 1, 1, 0, 0),
            ),
            Candle(
                high=100.6,
                low=100.4,
                open=100.58,
                close=100.48,
                volume=1010,
                close_time=datetime(2025, 1, 1, 0, 5),
            ),
            Candle(
                high=100.7,
                low=100.45,
                open=100.48,
                close=100.63,
                volume=1011,
                close_time=datetime(2025, 1, 1, 0, 10),
            ),
        ],
        "candle": Candle(high=100.8, low=100.6, open=100.63, close=100.7, volume=1012),
        "expectations": [
            lambda repo: repo.should_receive("upsert")
            .with_args(id=11, segment=Segment)
            .and_return(None)
            .times(1),
            lambda repo: repo.should_receive("neighbors")
            .with_args(id=11, limit=4)
            .and_return(
                [
                    NearestNeighbor(
                        id=7,
                        payload=Payload(
                            category=Category.BULL,
                            profit=20,
                            risk=10,
                            profit_risk_ratio=200,
                        ),
                    ),
                    NearestNeighbor(
                        id=8,
                        payload=Payload(
                            category=Category.BULL,
                            profit=25,
                            risk=10,
                            profit_risk_ratio=250,
                        ),
                    ),
                    NearestNeighbor(
                        id=9,
                        payload=Payload(
                            category=Category.BULL,
                            profit=5,
                            risk=10,
                            profit_risk_ratio=50,
                        ),
                    ),
                    NearestNeighbor(
                        id=10,
                        payload=Payload(
                            category=Category.WISHFUL,
                            profit=-5,
                            risk=5,
                            profit_risk_ratio=-100,
                        ),
                    ),
                ]
            )
            .times(1),
        ],
        "expected_states": [
            "not_ready",
            "on_market_downtrend",
            "off_market_cooldown",
            "off_market_uptrend",
        ],
        "expected_cooldown_counter": 3,
        "expected_prelude": [],
        "expected_order": Order(action=Action.NONE, entry=0, sl=0, tp=0),
        "expected_payload": Payload(
            category=Category.NONE, profit=0, risk=0.1, profit_risk_ratio=0
        ),
        "expected_total": 0.15,
    },
    {
        "name": "7. Not_ready -> on_market_downtrend. Reversal candle. SL is triggered",
        "last_id": 10,
        "neighbor_limit": 4,
        "initial_candles": [
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1000),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1001),
            Candle(high=100.6, low=100.2, open=100.45, close=100.48, volume=1002),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1003),
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1004),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1005),
            Candle(high=100.7, low=100.6, open=100.45, close=100.48, volume=1006),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1007),
            Candle(high=100.7, low=100.5, open=100.58, close=100.68, volume=1008),
            Candle(
                high=100.7,
                low=100.5,
                open=100.68,
                close=100.58,
                volume=1009,
                close_time=datetime(2025, 1, 1, 0, 0),
            ),
            Candle(
                high=100.6,
                low=100.4,
                open=100.58,
                close=100.48,
                volume=1010,
                close_time=datetime(2025, 1, 1, 0, 5),
            ),
            Candle(
                high=100.7,
                low=100.35,
                open=100.48,
                close=100.63,
                volume=1011,
                close_time=datetime(2025, 1, 1, 0, 10),
            ),
        ],
        "candle": Candle(high=100.8, low=100.6, open=100.63, close=100.7, volume=1012),
        "expectations": [
            lambda repo: repo.should_receive("upsert")
            .with_args(id=11, segment=Segment)
            .and_return(None)
            .times(1),
            lambda repo: repo.should_receive("neighbors")
            .with_args(id=11, limit=4)
            .and_return(
                [
                    NearestNeighbor(
                        id=7,
                        payload=Payload(
                            category=Category.BULL,
                            profit=20,
                            risk=10,
                            profit_risk_ratio=200,
                        ),
                    ),
                    NearestNeighbor(
                        id=8,
                        payload=Payload(
                            category=Category.BULL,
                            profit=25,
                            risk=10,
                            profit_risk_ratio=250,
                        ),
                    ),
                    NearestNeighbor(
                        id=9,
                        payload=Payload(
                            category=Category.BULL,
                            profit=5,
                            risk=10,
                            profit_risk_ratio=50,
                        ),
                    ),
                    NearestNeighbor(
                        id=10,
                        payload=Payload(
                            category=Category.WISHFUL,
                            profit=-5,
                            risk=5,
                            profit_risk_ratio=-100,
                        ),
                    ),
                ]
            )
            .times(1),
        ],
        "expected_states": [
            "not_ready",
            "on_market_downtrend",
            "off_market_cooldown",
            "off_market_uptrend",
        ],
        "expected_cooldown_counter": 3,
        "expected_prelude": [],
        "expected_order": Order(action=Action.NONE, entry=0, sl=0, tp=0),
        "expected_payload": Payload(
            category=Category.NONE, profit=0, risk=0.1, profit_risk_ratio=0
        ),
        "expected_total": -0.08,
    },
    {
        "name": "8. Not_ready -> on_market_downtrend -> reversal candle -> off_market_cooldown -> cooldown timer passed-> off_market",
        "last_id": 10,
        "neighbor_limit": 4,
        "initial_candles": [
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1000),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1001),
            Candle(high=100.6, low=100.2, open=100.45, close=100.48, volume=1002),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1003),
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1004),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1005),
            Candle(high=100.7, low=100.6, open=100.45, close=100.48, volume=1006),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1007),
            Candle(high=100.7, low=100.5, open=100.58, close=100.68, volume=1008),
            Candle(
                high=100.7,
                low=100.5,
                open=100.68,
                close=100.58,
                volume=1009,
                close_time=datetime(2025, 1, 1, 0, 0),
            ),
            Candle(
                high=100.6,
                low=100.4,
                open=100.58,
                close=100.48,
                volume=1010,
                close_time=datetime(2025, 1, 1, 0, 5),
            ),
            Candle(
                high=100.7,
                low=100.41,
                open=100.48,
                close=100.63,
                volume=1011,
                close_time=datetime(2025, 1, 1, 0, 10),
            ),
            Candle(high=100.55, low=100.8, open=100.63, close=100.7, volume=1012),
            Candle(high=100.8, low=100.55, open=100.7, close=100.6, volume=1013),
            Candle(high=108, low=100.55, open=100.6, close=100.7, volume=1014),
            Candle(high=108, low=100.45, open=100.7, close=100.5, volume=1015),
        ],
        "candle": Candle(high=101, low=100.7, open=100.8, close=100.9, volume=1016),
        "expectations": [
            lambda repo: repo.should_receive("upsert")
            .with_args(id=11, segment=Segment)
            .and_return(None)
            .times(1),
            lambda repo: repo.should_receive("neighbors")
            .with_args(id=11, limit=4)
            .and_return(
                [
                    NearestNeighbor(
                        id=7,
                        payload=Payload(
                            category=Category.BULL,
                            profit=20,
                            risk=10,
                            profit_risk_ratio=200,
                        ),
                    ),
                    NearestNeighbor(
                        id=8,
                        payload=Payload(
                            category=Category.BULL,
                            profit=25,
                            risk=10,
                            profit_risk_ratio=250,
                        ),
                    ),
                    NearestNeighbor(
                        id=9,
                        payload=Payload(
                            category=Category.BULL,
                            profit=5,
                            risk=10,
                            profit_risk_ratio=50,
                        ),
                    ),
                    NearestNeighbor(
                        id=10,
                        payload=Payload(
                            category=Category.WISHFUL,
                            profit=-5,
                            risk=5,
                            profit_risk_ratio=-100,
                        ),
                    ),
                ]
            )
            .times(1),
        ],
        "expected_states": [
            "not_ready",
            "on_market_downtrend",
            "off_market_cooldown",
            "off_market",
        ],
        "expected_cooldown_counter": 0,
        "expected_prelude": [],
        "expected_order": Order(),
        "expected_payload": Payload(),
        "expected_total": 0.15,
    },
    {
        "name": "9. Not_ready -> on_market_downtrend -> reversal candle -> off_market_cooldown -> off_market_uptrend",
        "last_id": 10,
        "neighbor_limit": 4,
        "initial_candles": [
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1000),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1001),
            Candle(high=100.6, low=100.2, open=100.45, close=100.48, volume=1002),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1003),
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1004),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1005),
            Candle(high=100.7, low=100.6, open=100.45, close=100.48, volume=1006),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1007),
            Candle(high=100.7, low=100.5, open=100.58, close=100.68, volume=1008),
            Candle(
                high=100.7,
                low=100.5,
                open=100.68,
                close=100.58,
                volume=1009,
                close_time=datetime(2025, 1, 1, 0, 0),
            ),
            Candle(
                high=100.6,
                low=100.4,
                open=100.58,
                close=100.48,
                volume=1010,
                close_time=datetime(2025, 1, 1, 0, 5),
            ),
            Candle(
                high=100.7,
                low=100.41,
                open=100.48,
                close=100.63,
                volume=1011,
                close_time=datetime(2025, 1, 1, 0, 10),
            ),
            Candle(high=100.55, low=100.8, open=100.63, close=100.7, volume=1012),
        ],
        "candle": Candle(high=100.6, low=100.9, open=100.7, close=100.8, volume=1013),
        "expectations": [
            lambda repo: repo.should_receive("upsert")
            .with_args(id=11, segment=Segment)
            .and_return(None)
            .times(1),
            lambda repo: repo.should_receive("neighbors")
            .with_args(id=11, limit=4)
            .and_return(
                [
                    NearestNeighbor(
                        id=7,
                        payload=Payload(
                            category=Category.BULL,
                            profit=20,
                            risk=10,
                            profit_risk_ratio=200,
                        ),
                    ),
                    NearestNeighbor(
                        id=8,
                        payload=Payload(
                            category=Category.BULL,
                            profit=25,
                            risk=10,
                            profit_risk_ratio=250,
                        ),
                    ),
                    NearestNeighbor(
                        id=9,
                        payload=Payload(
                            category=Category.BULL,
                            profit=5,
                            risk=10,
                            profit_risk_ratio=50,
                        ),
                    ),
                    NearestNeighbor(
                        id=10,
                        payload=Payload(
                            category=Category.WISHFUL,
                            profit=-5,
                            risk=5,
                            profit_risk_ratio=-100,
                        ),
                    ),
                ]
            )
            .times(1),
        ],
        "expected_states": [
            "not_ready",
            "on_market_downtrend",
            "off_market_cooldown",
            "off_market_uptrend",
        ],
        "expected_cooldown_counter": 2,
        "expected_prelude": [],
        "expected_order": Order(),
        "expected_payload": Payload(
            category=Category.NONE, profit=0, risk=-0.2, profit_risk_ratio=0
        ),
        "expected_total": 0.15,
    },
    {
        "name": "10. Not_ready -> off_market_downtrend",
        "last_id": 10,
        "neighbor_limit": 4,
        "initial_candles": [
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1000),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1001),
            Candle(high=100.6, low=100.2, open=100.45, close=100.48, volume=1002),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1003),
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1004),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1005),
            Candle(high=100.7, low=100.6, open=100.45, close=100.48, volume=1006),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1007),
            Candle(high=100.7, low=100.5, open=100.58, close=100.68, volume=1008),
            Candle(
                high=100.7,
                low=100.5,
                open=100.68,
                close=100.58,
                volume=1009,
                close_time=datetime(2025, 1, 1, 0, 0),
            ),
        ],
        "candle": Candle(
            high=100.6,
            low=100.4,
            open=100.58,
            close=100.48,
            volume=1010,
            close_time=datetime(2025, 1, 1, 0, 5),
        ),
        "expectations": [
            lambda repo: repo.should_receive("upsert")
            .with_args(id=11, segment=Segment)
            .and_return(None)
            .times(1),
            lambda repo: repo.should_receive("neighbors")
            .with_args(id=11, limit=4)
            .and_return(
                [
                    NearestNeighbor(
                        id=7,
                        payload=Payload(
                            category=Category.BULL,
                            profit=20,
                            risk=10,
                            profit_risk_ratio=200,
                        ),
                    ),
                    NearestNeighbor(
                        id=8,
                        payload=Payload(
                            category=Category.BULL,
                            profit=25,
                            risk=10,
                            profit_risk_ratio=250,
                        ),
                    ),
                    NearestNeighbor(
                        id=9,
                        payload=Payload(
                            category=Category.BEAR,
                            profit=5,
                            risk=10,
                            profit_risk_ratio=50,
                        ),
                    ),
                    NearestNeighbor(
                        id=10,
                        payload=Payload(
                            category=Category.WISHFUL,
                            profit=-5,
                            risk=5,
                            profit_risk_ratio=-100,
                        ),
                    ),
                ]
            )
            .times(1),
        ],
        "expected_states": ["not_ready", "off_market_downtrend"],
        "expected_cooldown_counter": 0,
        "expected_prelude": [],
        "expected_order": Order(action=Action.NONE, entry=0, sl=0, tp=0),
        "expected_payload": Payload(
            category=Category.NONE, profit=0, risk=0.08, profit_risk_ratio=0
        ),
        "expected_total": 0,
    },
    {
        "name": "11. Not_ready -> off_market_downtrend -> reversal candle -> off_market",
        "last_id": 10,
        "neighbor_limit": 4,
        "initial_candles": [
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1000),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1001),
            Candle(high=100.6, low=100.2, open=100.45, close=100.48, volume=1002),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1003),
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1004),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1005),
            Candle(high=100.7, low=100.6, open=100.45, close=100.48, volume=1006),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1007),
            Candle(high=100.7, low=100.5, open=100.58, close=100.68, volume=1008),
            Candle(
                high=100.7,
                low=100.5,
                open=100.68,
                close=100.58,
                volume=1009,
                close_time=datetime(2025, 1, 1, 0, 0),
            ),
            Candle(
                high=100.6,
                low=100.4,
                open=100.58,
                close=100.48,
                volume=1010,
                close_time=datetime(2025, 1, 1, 0, 5),
            ),
        ],
        "candle": Candle(
            high=100.6,
            low=100.4,
            open=100.48,
            close=100.58,
            volume=1010,
            close_time=datetime(2025, 1, 1, 0, 15),
        ),
        "expectations": [
            lambda repo: repo.should_receive("upsert")
            .with_args(id=11, segment=Segment)
            .and_return(None)
            .times(1),
            lambda repo: repo.should_receive("neighbors")
            .with_args(id=11, limit=4)
            .and_return(
                [
                    NearestNeighbor(
                        id=7,
                        payload=Payload(
                            category=Category.BULL,
                            profit=20,
                            risk=10,
                            profit_risk_ratio=200,
                        ),
                    ),
                    NearestNeighbor(
                        id=8,
                        payload=Payload(
                            category=Category.BULL,
                            profit=25,
                            risk=10,
                            profit_risk_ratio=250,
                        ),
                    ),
                    NearestNeighbor(
                        id=9,
                        payload=Payload(
                            category=Category.BEAR,
                            profit=5,
                            risk=10,
                            profit_risk_ratio=50,
                        ),
                    ),
                    NearestNeighbor(
                        id=10,
                        payload=Payload(
                            category=Category.WISHFUL,
                            profit=-5,
                            risk=5,
                            profit_risk_ratio=-100,
                        ),
                    ),
                ]
            )
            .times(1),
            lambda repo: repo.should_receive("update_payload")
            .with_args(
                id=11,
                payload=Payload(
                    category=Category.BULL,
                    profit=0.09999999999999432,
                    risk=0.0799999999999983,
                    profit_risk_ratio=124.99999999999555,
                ),
            )
            .and_return(None)
            .times(1),
        ],
        "expected_states": ["not_ready", "off_market_downtrend", "off_market"],
        "expected_cooldown_counter": 0,
        "expected_prelude": [],
        "expected_order": Order(action=Action.NONE, entry=0, sl=0, tp=0),
        "expected_payload": Payload(
            category=Category.NONE, profit=0, risk=0, profit_risk_ratio=0
        ),
        "expected_total": 0,
    },
    {
        "name": "12. Not_ready -> off_market_downtrend -> continual candle -> off_market",
        "last_id": 10,
        "neighbor_limit": 4,
        "initial_candles": [
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1000),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1001),
            Candle(high=100.6, low=100.2, open=100.45, close=100.48, volume=1002),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1003),
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1004),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1005),
            Candle(high=100.7, low=100.6, open=100.45, close=100.48, volume=1006),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1007),
            Candle(high=100.7, low=100.5, open=100.58, close=100.68, volume=1008),
            Candle(
                high=100.7,
                low=100.5,
                open=100.68,
                close=100.58,
                volume=1009,
                close_time=datetime(2025, 1, 1, 0, 0),
            ),
            Candle(
                high=100.6,
                low=100.4,
                open=100.58,
                close=100.48,
                volume=1010,
                close_time=datetime(2025, 1, 1, 0, 5),
            ),
        ],
        "candle": Candle(
            high=100.5,
            low=100.3,
            open=100.48,
            close=100.38,
            volume=1010,
            close_time=datetime(2025, 1, 1, 0, 15),
        ),
        "expectations": [
            lambda repo: repo.should_receive("upsert")
            .with_args(id=11, segment=Segment)
            .and_return(None)
            .times(1),
            lambda repo: repo.should_receive("neighbors")
            .with_args(id=11, limit=4)
            .and_return(
                [
                    NearestNeighbor(
                        id=7,
                        payload=Payload(
                            category=Category.BULL,
                            profit=20,
                            risk=10,
                            profit_risk_ratio=200,
                        ),
                    ),
                    NearestNeighbor(
                        id=8,
                        payload=Payload(
                            category=Category.BULL,
                            profit=25,
                            risk=10,
                            profit_risk_ratio=250,
                        ),
                    ),
                    NearestNeighbor(
                        id=9,
                        payload=Payload(
                            category=Category.BEAR,
                            profit=5,
                            risk=10,
                            profit_risk_ratio=50,
                        ),
                    ),
                    NearestNeighbor(
                        id=10,
                        payload=Payload(
                            category=Category.WISHFUL,
                            profit=-5,
                            risk=5,
                            profit_risk_ratio=-100,
                        ),
                    ),
                ]
            )
            .times(1),
            lambda repo: repo.should_receive("update_payload")
            .with_args(
                id=11,
                payload=Payload(
                    category=Category.WISHFUL,
                    profit=-0.10000000000000853,
                    risk=0.0799999999999983,
                    profit_risk_ratio=-125.00000000001333,
                ),
            )
            .and_return(None)
            .times(1),
        ],
        "expected_states": ["not_ready", "off_market_downtrend", "off_market"],
        "expected_cooldown_counter": 0,
        "expected_prelude": [],
        "expected_order": Order(action=Action.NONE, entry=0, sl=0, tp=0),
        "expected_payload": Payload(
            category=Category.NONE, profit=0, risk=0, profit_risk_ratio=0
        ),
        "expected_total": 0,
    },
    {
        "name": "13. Not_ready -> off_market_uptrend -> reversal candle -> off_market",
        "last_id": 10,
        "neighbor_limit": 4,
        "initial_candles": [
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1000),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1001),
            Candle(high=100.6, low=100.2, open=100.45, close=100.48, volume=1002),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1003),
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1004),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1005),
            Candle(high=100.7, low=100.6, open=100.45, close=100.48, volume=1006),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1007),
            Candle(high=100.7, low=100.5, open=100.58, close=100.68, volume=1008),
            Candle(
                high=100.8,
                low=100.6,
                open=100.68,
                close=100.78,
                volume=1009,
                close_time=datetime(2025, 1, 1, 0, 0),
            ),
            Candle(
                high=100.9,
                low=100.7,
                open=100.78,
                close=100.88,
                volume=1010,
                close_time=datetime(2025, 1, 1, 0, 5),
            ),
        ],
        "candle": Candle(
            high=100.9,
            low=100.7,
            open=100.88,
            close=100.78,
            volume=1010,
            close_time=datetime(2025, 1, 1, 0, 15),
        ),
        "expectations": [
            lambda repo: repo.should_receive("upsert")
            .with_args(id=11, segment=Segment)
            .and_return(None)
            .times(1),
            lambda repo: repo.should_receive("neighbors")
            .with_args(id=11, limit=4)
            .and_return(
                [
                    NearestNeighbor(
                        id=7,
                        payload=Payload(
                            category=Category.BULL,
                            profit=20,
                            risk=10,
                            profit_risk_ratio=200,
                        ),
                    ),
                    NearestNeighbor(
                        id=8,
                        payload=Payload(
                            category=Category.BULL,
                            profit=25,
                            risk=10,
                            profit_risk_ratio=250,
                        ),
                    ),
                    NearestNeighbor(
                        id=9,
                        payload=Payload(
                            category=Category.BEAR,
                            profit=5,
                            risk=10,
                            profit_risk_ratio=50,
                        ),
                    ),
                    NearestNeighbor(
                        id=10,
                        payload=Payload(
                            category=Category.WISHFUL,
                            profit=-5,
                            risk=5,
                            profit_risk_ratio=-100,
                        ),
                    ),
                ]
            )
            .times(1),
            lambda repo: repo.should_receive("update_payload")
            .with_args(
                id=11,
                payload=Payload(
                    category=Category.BEAR,
                    profit=0.09999999999999432,
                    risk=0.020000000000010232,
                    profit_risk_ratio=499.9999999997158,
                ),
            )
            .and_return(None)
            .times(1),
        ],
        "expected_states": ["not_ready", "off_market_uptrend", "off_market"],
        "expected_cooldown_counter": 0,
        "expected_prelude": [],
        "expected_order": Order(action=Action.NONE, entry=0, sl=0, tp=0),
        "expected_payload": Payload(
            category=Category.NONE, profit=0, risk=0, profit_risk_ratio=0
        ),
        "expected_total": 0,
    },
    {
        "name": "14. Not_ready -> off_market_uptrend -> continual candle -> off_market",
        "last_id": 10,
        "neighbor_limit": 4,
        "initial_candles": [
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1000),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1001),
            Candle(high=100.6, low=100.2, open=100.45, close=100.48, volume=1002),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1003),
            Candle(high=100.5, low=100.4, open=100.45, close=100.48, volume=1004),
            Candle(high=100.4, low=100.3, open=100.55, close=100.58, volume=1005),
            Candle(high=100.7, low=100.6, open=100.45, close=100.48, volume=1006),
            Candle(high=100.6, low=100.5, open=100.55, close=100.58, volume=1007),
            Candle(high=100.7, low=100.5, open=100.58, close=100.68, volume=1008),
            Candle(
                high=100.8,
                low=100.6,
                open=100.68,
                close=100.78,
                volume=1009,
                close_time=datetime(2025, 1, 1, 0, 0),
            ),
            Candle(
                high=100.9,
                low=100.7,
                open=100.78,
                close=100.88,
                volume=1010,
                close_time=datetime(2025, 1, 1, 0, 5),
            ),
        ],
        "candle": Candle(
            high=101.1,
            low=100.8,
            open=100.88,
            close=101,
            volume=1010,
            close_time=datetime(2025, 1, 1, 0, 15),
        ),
        "expectations": [
            lambda repo: repo.should_receive("upsert")
            .with_args(id=11, segment=Segment)
            .and_return(None)
            .times(1),
            lambda repo: repo.should_receive("neighbors")
            .with_args(id=11, limit=4)
            .and_return(
                [
                    NearestNeighbor(
                        id=7,
                        payload=Payload(
                            category=Category.BULL,
                            profit=20,
                            risk=10,
                            profit_risk_ratio=200,
                        ),
                    ),
                    NearestNeighbor(
                        id=8,
                        payload=Payload(
                            category=Category.BULL,
                            profit=25,
                            risk=10,
                            profit_risk_ratio=250,
                        ),
                    ),
                    NearestNeighbor(
                        id=9,
                        payload=Payload(
                            category=Category.BEAR,
                            profit=5,
                            risk=10,
                            profit_risk_ratio=50,
                        ),
                    ),
                    NearestNeighbor(
                        id=10,
                        payload=Payload(
                            category=Category.WISHFUL,
                            profit=-5,
                            risk=5,
                            profit_risk_ratio=-100,
                        ),
                    ),
                ]
            )
            .times(1),
            lambda repo: repo.should_receive("update_payload")
            .with_args(
                id=11,
                payload=Payload(
                    category=Category.WISHFUL,
                    profit=-0.12000000000000455,
                    risk=0.020000000000010232,
                    profit_risk_ratio=-599.9999999997158,
                ),
            )
            .and_return(None)
            .times(1),
        ],
        "expected_states": ["not_ready", "off_market_uptrend", "off_market"],
        "expected_cooldown_counter": 0,
        "expected_prelude": [],
        "expected_order": Order(action=Action.NONE, entry=0, sl=0, tp=0),
        "expected_payload": Payload(
            category=Category.NONE, profit=0, risk=0, profit_risk_ratio=0
        ),
        "expected_total": 0,
    },
]


@pytest.mark.parametrize(
    "case", handle_test_cases, ids=[c["name"] for c in handle_test_cases]
)
def test_trade_engine_FSM(case):
    repo = cast(Repository, flexmock())
    plotter = Plotter("data/candles/BTCUSDT/output")

    for setup in case.get("expectations", []):
        setup(repo)

    reversal_strategy_operator = ReversalStrategyOperator()
    prelude_operator = PreludeOperatorImpl()
    window_operator = WindowOperatorImpl(maxlen_window=11, ttl_days=180)
    counter_operator = CounterOperatorImpl(
        last_id=case["last_id"],
    )
    report_operator = ReportOperatorImpl()
    parameters_store = ParametersStoreImpl(
        prelude_len=4, neighbor_limit=case["neighbor_limit"], vector_ttl=120
    )

    fsm = TradeEngineFSM(
        repository=repo,
        strategy_operator=reversal_strategy_operator,
        prelude_operator=prelude_operator,
        window_operator=window_operator,
        counter_operator=counter_operator,
        report_operator=report_operator,
        parameters_store=parameters_store,
    )

    states = []
    num = 0
    for c in case["initial_candles"]:
        output = fsm.handle_first(c)
        if len(output.report.prelude) > 0:
            plotter.plot_full(
                prelude=output.report.prelude,
                candle=c,
                order=output.report.order,
                folder_name="",
                file_name=str(num),
                reason=output.report.reason,
            )
            num += 1
            fsm.parameters_store.clear_report()
        add(states, fsm.current_state.id)

    output = fsm.handle_first(case["candle"])
    if len(output.report.prelude) > 0:
        plotter.plot_full(
            prelude=output.report.prelude,
            candle=c,
            order=output.report.order,
            folder_name="",
            file_name=str(num),
            reason=output.report.reason,
        )
        fsm.parameters_store.clear_report()
    add(states, fsm.current_state.id)

    # Assertions

    assert states == case["expected_states"]

    assert fsm.counter_operator.cooldown_counter() == case["expected_cooldown_counter"]

    assert fsm.prelude_operator.get() == case["expected_prelude"]

    assert fsm.parameters_store.order().action == case["expected_order"].action
    assert round(fsm.parameters_store.order().entry, 2) == round(
        case["expected_order"].entry, 2
    )
    assert round(fsm.parameters_store.order().sl, 2) == round(
        case["expected_order"].sl, 2
    )
    assert round(fsm.parameters_store.order().tp, 2) == round(
        case["expected_order"].tp, 2
    )

    assert fsm.parameters_store.payload().category == case["expected_payload"].category

    assert round(fsm.parameters_store.payload().profit, 2) == round(
        case["expected_payload"].profit, 2
    )
    assert round(fsm.parameters_store.payload().risk, 2) == round(
        case["expected_payload"].risk, 2
    )
    assert round(fsm.parameters_store.payload().profit_risk_ratio, 2) == round(
        case["expected_payload"].profit_risk_ratio, 2
    )

    assert round(fsm.parameters_store.total(), 2) == round(case["expected_total"], 2)


def add(states: List[str], state: str) -> None:
    if len(states) == 0 or (len(states) > 0 and states[-1] != state):
        states.append(state)
        #
        #
