from __future__ import annotations

import argparse
import os
from collections.abc import Callable
from typing import Any

from oblidog_client import OblidogApiError, OblidogClient, OblidogError

from oblidog_integrations.integrations.demo import run as run_demo
from oblidog_integrations.integrations.ekartoteka import run as run_ekartoteka
from oblidog_integrations.integrations.ekartoteka.schema import (
    settlement_snapshot_schema,
)
from oblidog_integrations.integrations.iprzedszkole import run as run_iprzedszkole
from oblidog_integrations.integrations.iprzedszkole.schema import receivables_schema
from oblidog_integrations.integrations.nju import run as run_nju
from oblidog_integrations.integrations.nju.schema import account_summary_schema
from oblidog_integrations.logging import configure_logging
from oblidog_integrations.reporting import IntegrationRunner, run_with_reporting

INTEGRATIONS: dict[str, IntegrationRunner] = {
    "demo": run_demo,
    "ekartoteka": run_ekartoteka,
    "iprzedszkole": run_iprzedszkole,
    "nju": run_nju,
}


SCHEMA_BUILDERS: dict[str, Callable[[], dict[str, Any]]] = {
    "ekartoteka": settlement_snapshot_schema,
    "iprzedszkole": receivables_schema,
    "nju": account_summary_schema,
}


def _register_schema(integration: str) -> None:
    base_url = os.getenv("OBLIDOG_URL")
    if not base_url:
        raise SystemExit("Missing required environment variable: OBLIDOG_URL")
    api_key = os.getenv("OBLIDOG_API_KEY")
    if not api_key:
        raise SystemExit("Missing required environment variable: OBLIDOG_API_KEY")

    try:
        with OblidogClient(base_url=base_url, api_key=api_key) as client:
            active = client.category_data.ensure_schema(SCHEMA_BUILDERS[integration]())
    except OblidogApiError as error:
        if error.code == "category_schema_conflict":
            version = error.params.get("active_schema_version")
            active_version = f" v{version}" if type(version) is int else ""
            raise SystemExit(
                f"{integration}: active schema{active_version} differs. "
                "Review it in the category's Custom fields in Oblidog Ledger."
            ) from None
        raise SystemExit(
            f"{integration}: schema registration failed (HTTP {error.status_code})."
        ) from None
    except OblidogError as error:
        raise SystemExit(
            f"{integration}: schema registration failed ({type(error).__name__})."
        ) from None
    print(f"{integration}: active category schema v{active.version}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run an Oblidog integration")
    parser.add_argument("integration", choices=sorted(INTEGRATIONS))
    parser.add_argument(
        "--register-schema",
        action="store_true",
        help="Register the category data schema without running a sync",
    )
    return parser


def main() -> None:
    configure_logging()
    parser = build_parser()
    args = parser.parse_args()
    if args.register_schema:
        if args.integration not in SCHEMA_BUILDERS:
            parser.error(f"{args.integration} has no category data schema")
        _register_schema(args.integration)
        return
    try:
        run_with_reporting(args.integration, INTEGRATIONS[args.integration])
    except Exception:
        # run_with_reporting already logged the failure once.
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
