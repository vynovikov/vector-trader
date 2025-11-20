import os
import sys

# Получаем путь к текущему скрипту
current_dir = os.path.dirname(os.path.abspath(__file__))

# Поднимаемся на два уровня выше, чтобы попасть в корневой каталог проекта (ml-agent)
# Путь может быть другим, в зависимости от того, где находится config.py
project_root = os.path.abspath(os.path.join(current_dir, ".."))

# Добавляем корневой каталог в sys.path
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from config.config import qdrant_config
from marker.marker import Marker
from services.counter_operator.counter_operator import CounterOperatorImpl
from services.estimator.reversal_estimator import ReversalEstimator
from services.parameters_store.parameters_store import ParametersStoreImpl
from services.plotter.plotter import Plotter
from services.prelude_operator.prelude_operator import PreludeOperatorImpl
from services.report_operator.report_operator import ReportOperatorImpl
from services.repository import QdrantRepository
from services.strategy_operator.reversal_strategy_operator import (
    ReversalStrategyOperator,
)
from services.trade_engine import TradeEngineFSM
from services.window_operator.window_operator import WindowOperatorImpl
from utils.candle_utils import get_candles
from utils.read_data import read_data


def get_repository(symbol: str) -> QdrantRepository:
    config = qdrant_config
    repository = QdrantRepository(symbol=symbol, config=config)
    return repository


if __name__ == "__main__":
    repository = get_repository(symbol="BTCUSDT")

    repository.clear_collection()

    plotter = Plotter("data/candles/BTCUSDT/output")

    base_df = read_data(
        input_file="data/candles/BTCUSDT/ma_added/BTCUSDT_5m_last_two_months_ma.csv",
        offset_hours=24 * 7 * 0,
        limit_hours=24 * 7 * 1,
    )
    populate = True

    last_id = 0

    if populate:

        estimator = ReversalEstimator()
        marker = Marker(a_len=4, estimator=estimator)
        segments = marker.mark(base_df)

        for id, segment in enumerate(segments):
            segment.update_pattern_characteristics(
                candles_limit=4,
                ma_50s=base_df["ma_50"].tolist(),
                ma_200s=base_df["ma_200"].tolist(),
            )
            repository.upsert(id, segment)
            # plotter.plot_simple(
            #    candles=segment.Trend, folder_name="segments", file_name=str(id)
            # )

        last_id = len(segments) - 1
    else:
        last_id = repository.count_all() - 1

    reversal_strategy_operator = ReversalStrategyOperator()
    prelude_operator = PreludeOperatorImpl()
    window_operator = WindowOperatorImpl()
    counter_operator = CounterOperatorImpl(last_id=last_id)
    report_operator = ReportOperatorImpl()
    parameters_store = ParametersStoreImpl(
        prelude_len=4,
        neighbor_limit=4,
        vector_ttl=120,
        window_len=11,
    )

    fsm = TradeEngineFSM(
        repository=repository,
        strategy_operator=reversal_strategy_operator,
        prelude_operator=prelude_operator,
        window_operator=window_operator,
        counter_operator=counter_operator,
        report_operator=report_operator,
        parameters_store=parameters_store,
    )

    candles_df = read_data(
        input_file="data/candles/BTCUSDT/ma_added/BTCUSDT_5m_last_two_months_ma.csv",
        offset_hours=24 * 7 * 0,
        limit_hours=24 * 7 * 1,
    )
    candles = get_candles(candles_df)
    deal_number = 0

    for candle in candles:
        decision = fsm.handle_first(candle)
        if len(decision.report.prelude) > 0:
            print(
                f"{deal_number}. {decision.report.reason}. Total: {fsm.parameters_store.total()}"
            )

            deal_number += 1

            plotter.plot_full(
                prelude=decision.report.prelude,
                candle=candle,
                order=decision.report.order,
                folder_name="deals",
                file_name=str(deal_number),
                reason=decision.report.reason,
            )
            fsm.parameters_store.clear_report()
