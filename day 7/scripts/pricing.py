"""Unit economics: what one user costs, and what to charge.

The fixed costs below are example assumptions. Replace them with real quotes.
"""

from app.capacity import Load, estimate, price_per_user

SCENARIOS = {
    "long context, no cache": Load(),
    "short context": Load(input_tokens=900, output_tokens=150),
    "short context + 30% cache": Load(
        input_tokens=900, output_tokens=150, cache_hit_share=0.30
    ),
}
FIXED_MONTH_USD = (
    65.0  # 2 small app instances + load balancer (99.5% availability)
    + 90.0  # managed PostgreSQL with hourly backups (1h RPO)
    + 20.0  # managed Redis for shared cache and rate limit
    + 15.0  # encrypted off-site backup storage
    + 60.0  # monitoring, alerts, and log retention
    + 50.0  # support, incident, and CI/CD tooling
)  # $300/month total fixed estimate
MARGIN = 0.70


def main() -> None:
    print(f"10,000 users, fixed cost ${FIXED_MONTH_USD:,.0f}/month, margin {MARGIN:.0%}")
    print(f"{'scenario':28}{'model $/mo':>12}{'cost/user':>12}{'price/user':>12}")
    for name, load in SCENARIOS.items():
        model = estimate(load)["model_cost_per_month"]
        unit = price_per_user(model, FIXED_MONTH_USD, load.users, MARGIN)
        print(
            f"{name:28}{model:>12,.2f}{unit['cost_per_user']:>12.4f}"
            f"{unit['price_per_user']:>12.4f}"
        )


if __name__ == "__main__":
    main()
