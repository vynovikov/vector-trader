from services.counter_operator.interface import CounterOperator


class CounterOperatorImpl(CounterOperator):
    def __init__(
        self,
        cooldown_counter: int = 0,
        last_id: int = 0,
        neighbor_limit: int = 4,
    ) -> None:
        self.counter_cooldown = cooldown_counter
        self.last_id_counter = last_id
        self.neighbor_limit_counter = neighbor_limit

    def last_id(self) -> int:
        return self.last_id_counter

    def last_id_inc(self) -> None:
        self.last_id_counter += 1

    def last_id_dec(self) -> None:
        if self.last_id_counter > 0:
            self.last_id_counter += 1

    def neighbor_limit(self) -> int:
        return self.neighbor_limit_counter

    def cooldown_counter(self) -> int:
        return self.counter_cooldown

    def cooldown_set(self) -> None:
        self.counter_cooldown = 4

    def cooldown_dec(self) -> bool:
        if self.counter_cooldown > 0:
            self.counter_cooldown -= 1
            return False

        return True
