"""Find the months where a big move starts, such as a big rise in mortgage rates."""

import pandas as pd


def big_moves(values: pd.Series, points: float, months: int = 12) -> pd.Series:
    """Return True in each month where a big move starts, False elsewhere.

    A move is a change of at least `points` (or at most `points`, when negative) against
    `months` rows earlier. A month starts an event when it crosses that line, the month
    before did not, and at least `months` rows have passed since the last event.
    Rows must be one month apart with no gaps. Raises ValueError when `points` is 0.
    """
    if points == 0:
        raise ValueError("points must be above or below 0, not 0")

    change = values - values.shift(months)

    # NaN compares as False, so the first `months` rows can never cross the line.
    if points > 0:
        over_line = change >= points
    else:
        over_line = change <= points

    is_event = []
    last_event_row = None

    for row in range(len(values)):
        crossed_now = bool(over_line.iloc[row])
        crossed_before = row > 0 and bool(over_line.iloc[row - 1])
        far_enough = last_event_row is None or row - last_event_row >= months

        # The first month over the line, not the month of the largest change: only the
        # first is known at the time, so using the largest would be look-ahead bias.
        if crossed_now and not crossed_before and far_enough:
            is_event.append(True)
            last_event_row = row
        else:
            is_event.append(False)

    return pd.Series(is_event, index=values.index)
