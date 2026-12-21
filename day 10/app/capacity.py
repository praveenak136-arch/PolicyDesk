"""Back-of-the-envelope estimates. Every input is an assumption: write it down."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Load:
    users: int = 10_000
    daily_active_share: float = 0.20
    questions_per_active_user: float = 5
    peak_hour_share: float = 0.15
    burst_factor: float = 5
    input_tokens: int = 3_000
    output_tokens: int = 500
    model_seconds: float = 2.0
    cache_hit_share: float = 0.0
    price_input_per_million: float = 0.30
    price_output_per_million: float = 2.50


def estimate(load: Load) -> dict[str, float]:
    """Estimate request rates, concurrency, token volume, and model cost from Load."""
    # Total daily questions = total users * active user fraction * questions per active user.
    questions = load.users * load.daily_active_share * load.questions_per_active_user
    # Peak-hour arrival rate = daily questions in peak hour / 3,600 seconds per hour.
    peak = questions * load.peak_hour_share / 3600
    # Short-term burst rate = steady peak-hour rate * burst multiplier.
    burst = peak * load.burst_factor
    # Only cache misses reach the model: daily model calls = questions * (1 - cache_hit_share).
    calls = questions * (1 - load.cache_hit_share)
    # Daily token volume = model calls * average tokens per call for input and output.
    input_tokens = calls * load.input_tokens
    output_tokens = calls * load.output_tokens
    # Daily model cost = (input tokens * input rate + output tokens * output rate) / 1,000,000.
    cost_day = (
        input_tokens * load.price_input_per_million
        + output_tokens * load.price_output_per_million
    ) / 1_000_000
    return {
        "questions_per_day": questions,
        # Average arrival rate = daily questions / 86,400 seconds per day.
        "average_per_second": questions / 86_400,
        "peak_per_second": peak,
        "burst_per_second": burst,
        # Little's law (L = lambda * W): in-flight calls = burst miss rate * model latency.
        "model_calls_in_flight": burst * (1 - load.cache_hit_share) * load.model_seconds,
        "input_tokens_per_day": input_tokens,
        "output_tokens_per_day": output_tokens,
        "model_cost_per_day": cost_day,
        # Monthly model cost assumes a 30-day billing month.
        "model_cost_per_month": cost_day * 30,
    }


def price_per_user(
    model_month: float, fixed_month: float, users: int, gross_margin: float
) -> dict[str, float]:
    """The monthly price per user that gives the wanted gross margin."""
    if users <= 0 or not 0 <= gross_margin < 1:
        raise ValueError("users must be positive and margin between 0 and 1")
    # Cost per user spreads total monthly variable + fixed costs across all users.
    cost = (model_month + fixed_month) / users
    # Price = cost / (1 - gross_margin), because (price - cost) / price = gross_margin.
    return {"cost_per_user": cost, "price_per_user": cost / (1 - gross_margin)}
