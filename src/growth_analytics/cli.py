"""One command, three areas: unit economics, geo experiments and budget splits."""

from __future__ import annotations

import sys
from collections.abc import Callable, Sequence

from .budget.cli import main as budget_main
from .experiments.cli import main as experiment_main
from .metrics.cli import main as metrics_main

AREAS: dict[str, tuple[Callable[[list[str]], int], str]] = {
    "metrics": (metrics_main, "CAC payback, LTV, viral loops and A/B test sizing"),
    "experiment": (experiment_main, "design and read geo experiments with a synthetic control"),
    "budget": (budget_main, "fit response curves and split a budget across channels"),
}

USAGE = "usage: growth <area> <command> [options]\n\nareas:\n" + "\n".join(
    f"  {name:<11} {about}" for name, (_, about) in AREAS.items()
)


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("-h", "--help"):
        print(USAGE)
        return 0
    area = AREAS.get(args[0])
    if area is None:
        print(f"unknown command: {args[0]}\n\n{USAGE}", file=sys.stderr)
        return 2
    return area[0](args[1:])


if __name__ == "__main__":
    raise SystemExit(main())
