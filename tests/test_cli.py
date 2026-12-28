from __future__ import annotations

import json

import httpx
import pytest
from oblidog_client import OblidogClient

from oblidog_integrations import cli


def test_cli_dispatches_the_selected_adapter_through_reporting(monkeypatch) -> None:
    captured: dict[str, object] = {}
    runner = cli.INTEGRATIONS["nju"]

    monkeypatch.setattr(cli, "configure_logging", lambda: None)
    monkeypatch.setattr(
        cli,
        "run_with_reporting",
        lambda integration, selected: captured.update(
            integration=integration, runner=selected
        ),
    )
    monkeypatch.setattr("sys.argv", ["oblidog-integrations", "nju"])

    cli.main()

    assert captured == {"integration": "nju", "runner": runner}


def test_cli_converts_failures_to_nonzero_exit_without_raw_traceback(
    monkeypatch,
) -> None:
    monkeypatch.setattr(cli, "configure_logging", lambda: None)
    monkeypatch.setattr(
        cli,
        "run_with_reporting",
        lambda *_: (_ for _ in ()).throw(RuntimeError("sensitive failure")),
    )
    monkeypatch.setattr("sys.argv", ["oblidog-integrations", "nju"])

    with pytest.raises(SystemExit) as raised:
        cli.main()

    assert raised.value.code == 1
    assert raised.value.__cause__ is None


@pytest.mark.parametrize("integration", ["ekartoteka", "iprzedszkole", "nju"])
@pytest.mark.parametrize("status", [200, 201, 409])
def test_register_schema_uses_only_the_ledger_connection(
    monkeypatch, capsys, integration: str, status: int
) -> None:
    schema = cli.SCHEMA_BUILDERS[integration]()
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        assert request.method == "PUT"
        assert request.url.path == "/api/v1/integration/category/schema"
        assert request.headers["Authorization"] == "Bearer test-key"
        assert json.loads(request.content) == {"schema": schema}
        if status == 409:
            return httpx.Response(
                409,
                json={
                    "code": "category_schema_conflict",
                    "detail": "Server details for diagnostics",
                    "params": {"active_schema_version": 2},
                },
            )
        return httpx.Response(
            status,
            json={
                "version": 1,
                "schema": schema,
                "is_active": True,
                "created_at": "2026-12-01T10:00:00Z",
            },
        )

    def client_factory(**kwargs: str) -> OblidogClient:
        client = OblidogClient(**kwargs)
        client._client._httpx_args["transport"] = httpx.MockTransport(handler)
        return client

    monkeypatch.setattr(cli, "OblidogClient", client_factory)
    monkeypatch.setattr(cli, "configure_logging", lambda: None)
    monkeypatch.setenv("OBLIDOG_URL", "https://ledger.example.test")
    monkeypatch.setenv("OBLIDOG_API_KEY", "test-key")
    monkeypatch.setattr(
        "sys.argv", ["oblidog-integrations", integration, "--register-schema"]
    )

    if status == 409:
        with pytest.raises(SystemExit) as error:
            cli.main()
        assert "active schema v2 differs" in str(error.value)
        assert "Custom fields" in str(error.value)
        assert "Server details" not in str(error.value)
    else:
        cli.main()
        assert capsys.readouterr().out == f"{integration}: active category schema v1\n"

    assert len(requests) == 1


def test_registration_rejects_an_adapter_without_schema(monkeypatch, capsys) -> None:
    monkeypatch.setattr(cli, "configure_logging", lambda: None)
    monkeypatch.setattr(
        "sys.argv", ["oblidog-integrations", "demo", "--register-schema"]
    )

    with pytest.raises(SystemExit) as error:
        cli.main()

    assert error.value.code == 2
    assert "demo has no category data schema" in capsys.readouterr().err
