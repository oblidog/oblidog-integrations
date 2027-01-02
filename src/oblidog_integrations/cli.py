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


def _propose_schema(client: OblidogClient, definition: dict[str, Any]) -> str:
    active = client.category_data.schema()
    try:
        proposal = client.category_data.propose_schema(
            definition, expected_active_version=active.version
        )
    except OblidogApiError as error:
        if error.code == "category_schema_already_active":
            return f"active category schema v{active.version} already matches"
        raise

    if proposal is None:
        return f"pending proposal withdrawn; active category schema v{active.version}"
    return (
        f"proposal {proposal.id} submitted against active schema "
        f"v{proposal.base_version}. Review it in the category's Custom fields "
        "in Oblidog Ledger."
    )


def _manage_schema(integration: str, *, propose: bool) -> None:
    base_url = os.getenv("OBLIDOG_URL")
    if not base_url:
        raise SystemExit("Missing required environment variable: OBLIDOG_URL")
    api_key = os.getenv("OBLIDOG_API_KEY")
    if not api_key:
        raise SystemExit("Missing required environment variable: OBLIDOG_API_KEY")

    operation = "proposal" if propose else "registration"
    definition = SCHEMA_BUILDERS[integration]()
    try:
        with OblidogClient(base_url=base_url, api_key=api_key) as client:
            if propose:
                message = _propose_schema(client, definition)
            else:
                active = client.category_data.ensure_schema(definition)
                message = f"active category schema v{active.version}"
    except OblidogApiError as error:
        if propose and error.code in {
            "category_schema_not_found",
            "category_schema_not_configured",
        }:
            raise SystemExit(
                f"{integration}: no active category schema. Run --register-schema first."
            ) from None
        if error.code == "category_schema_conflict":
            version = error.params.get("active_schema_version")
            active_version = f" v{version}" if type(version) is int else ""
            reason = "changed during submission" if propose else "differs"
            raise SystemExit(
                f"{integration}: active schema{active_version} {reason}. "
                "Review it in the category's Custom fields in Oblidog Ledger."
            ) from None
        raise SystemExit(
            f"{integration}: schema {operation} failed (HTTP {error.status_code})."
        ) from None
    except OblidogError as error:
        raise SystemExit(
            f"{integration}: schema {operation} failed ({type(error).__name__})."
        ) from None
    print(f"{integration}: {message}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run an Oblidog integration")
    parser.add_argument("integration", choices=sorted(INTEGRATIONS))
    schema_actions = parser.add_mutually_exclusive_group()
    schema_actions.add_argument(
        "--register-schema",
        action="store_true",
        help="Register the category data schema without running a sync",
    )
    schema_actions.add_argument(
        "--propose-schema",
        action="store_true",
        help="Propose an update to the category data schema without running a sync",
    )
    return parser


def main() -> None:
    configure_logging()
    parser = build_parser()
    args = parser.parse_args()
    if args.register_schema or args.propose_schema:
        if args.integration not in SCHEMA_BUILDERS:
            parser.error(f"{args.integration} has no category data schema")
        _manage_schema(args.integration, propose=args.propose_schema)
        return
    try:
        run_with_reporting(args.integration, INTEGRATIONS[args.integration])
    except Exception:
        # run_with_reporting already logged the failure once.
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
