"""One in-memory assignment per ticket. Inputs are normalized observations, not wire JSON."""

from dataclasses import dataclass
from threading import Lock


@dataclass(frozen=True, slots=True)
class Reading:
    scope: str
    revision: int
    winner: int
    fit_for: int
    risk: int | None
    fit: int | None


def eligible(revision: int, authorized: bool, vacant: bool, reading: Reading) -> bool:
    """Test a candidate for automatic assignment using integer basis points."""
    return (
        authorized is True and vacant is True
        and type(revision) is int and revision > 0
        and type(reading.revision) is int and reading.revision == revision
        and type(reading.winner) is int and reading.winner in (0, 1)
        and type(reading.fit_for) is int and reading.fit_for == reading.winner
        and type(reading.risk) is int and 0 <= reading.risk <= 1000
        and type(reading.fit) is int and 9000 <= reading.fit <= 10000
    )


class Ticket:
    """A single recipient with one operation key, two candidate queues and revocable permission."""

    def __init__(self, scope: str, *, authorized: bool):
        if type(scope) is not str or not scope.strip() or type(authorized) is not bool:
            raise ValueError("Supply a trusted operation scope and an explicit boolean grant")
        self._lock = Lock()
        self._scope = scope
        self._revision = 1
        self._authorized = authorized
        self._assignments: list[Reading] = []

    def correct(self) -> None:
        with self._lock:
            self._revision += 1

    def revoke(self) -> None:
        with self._lock:
            self._authorized = False

    def assignments(self) -> tuple[Reading, ...]:
        with self._lock:
            return tuple(self._assignments)

    def commit(self, reading: Reading) -> str:
        """Return an explicit outcome. Only the first permitted delivery creates an assignment."""
        with self._lock:
            if (type(reading) is not Reading or type(reading.scope) is not str
                    or reading.scope != self._scope or not self._authorized):
                return "denied"
            if type(reading.revision) is not int or reading.revision != self._revision:
                return "stale"
            if eligible(self._revision, self._authorized, not self._assignments, reading):
                self._assignments.append(reading)
                return "assigned"
            if self._assignments:
                if eligible(self._revision, self._authorized, True, reading) and reading == self._assignments[0]:
                    return "duplicate"
                return "conflict"
            return "review"
