"""Pure cricket scoring and prediction rules shared by the API and unit tests."""

BUCKETS = ("0-5", "6-10", "11+")


def format_overs(legal_balls: int) -> str:
    legal_balls = max(0, int(legal_balls))
    return f"{legal_balls // 6}.{legal_balls % 6}"


def calculate_run_rate(runs: int, legal_balls: int) -> float:
    legal_balls = max(0, int(legal_balls))
    return round(int(runs) * 6 / legal_balls, 2) if legal_balls else 0.0


def is_legal_delivery(extras: str | None) -> bool:
    return extras not in ("wide", "no-ball")


def is_ball_faced(extras: str | None) -> bool:
    # A wide is not charged as a ball faced; a no-ball is.
    return extras != "wide"


def prediction_bucket(runs: int) -> str:
    runs = int(runs)
    return "0-5" if runs <= 5 else ("6-10" if runs <= 10 else "11+")


def prediction_points(predicted: str, actual: str) -> int:
    if predicted not in BUCKETS or actual not in BUCKETS:
        return 0
    distance = abs(BUCKETS.index(predicted) - BUCKETS.index(actual))
    return 10 if distance == 0 else (3 if distance == 1 else 0)


def calculate_delivery(batter_runs: int, extras: str | None = None, extras_runs: int = 0) -> dict:
    """Return a normalized delivery score for the supported demo extras.

    `extras_runs` is the number of extra runs excluding the automatic wide/no-ball
    penalty. Byes and leg-byes are not credited to the batter.
    """
    allowed = (None, "wide", "no-ball", "bye", "leg-bye")
    if extras not in allowed:
        raise ValueError("Unsupported extras type")
    batter_runs = int(batter_runs)
    extras_runs = int(extras_runs)
    if batter_runs < 0 or extras_runs < 0:
        raise ValueError("Runs cannot be negative")
    if extras in ("wide", "bye", "leg-bye") and batter_runs:
        raise ValueError("Batter runs are not valid for this extras type")
    if extras in (None, "wide", "no-ball") and extras_runs:
        raise ValueError("Additional extras are only valid for byes and leg-byes")
    if extras in ("bye", "leg-bye") and extras_runs < 1:
        raise ValueError("A bye or leg-bye must include at least one extra run")
    penalty = 1 if extras in ("wide", "no-ball") else 0
    total = batter_runs + extras_runs + penalty
    return {
        "runs": batter_runs,
        "extras_runs": extras_runs + penalty,
        "total_runs": total,
        "legal": is_legal_delivery(extras),
        "ball_faced": is_ball_faced(extras),
    }
