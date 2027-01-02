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


def _mock_ledger(monkeypatch, handler) -> None:
    def client_factory(**kwargs: str) -> OblidogClient:
        client = OblidogClient(**kwargs)
        client._client._httpx_args["transport"] = httpx.MockTransport(handler)
        return client

    monkeypatch.setattr(cli, "OblidogClient", client_factory)
    monkeypatch.setattr(cli, "configure_logging", lambda: None)
    monkeypatch.setenv("OBLIDOG_URL", "https://ledger.example.test")
    monkeypatch.setenv("OBLIDOG_API_KEY", "test-key")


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

    _mock_ledger(monkeypatch, handler)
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


@pytest.mark.parametrize(
    ("status", "code", "expected_text", "expected_calls"),
    [
        (200, None, "submitted against active schema v3", ["GET", "PUT"]),
        (204, None, "pending proposal withdrawn", ["GET", "PUT"]),
        (409, "category_schema_already_active", "v3 already matches", ["GET", "PUT"]),
        (
            409,
            "category_schema_conflict",
            "schema v4 changed during submission",
            ["GET", "PUT"],
        ),
        (404, "category_schema_not_found", "Run --register-schema first", ["GET"]),
    ],
)
def test_propose_schema_uses_active_version_and_reports_outcome(
    monkeypatch,
    capsys,
    status: int,
    code: str | None,
    expected_text: str,
    expected_calls: list[str],
) -> None:
    schema = cli.SCHEMA_BUILDERS["nju"]()
    calls: list[str] = []
    published_at = "2026-12-01T10:00:00Z"

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.method)
        assert request.headers["Authorization"] == "Bearer test-key"
        if request.method == "GET":
            assert request.url.path == "/api/v1/integration/category/schema"
            if status == 404:
                return httpx.Response(
                    404, json={"code": code, "detail": "Not found", "params": {}}
                )
            return httpx.Response(
                200,
                json={
                    "schema": {"type": "object"},
                    "version": 3,
                    "is_active": True,
                    "created_at": published_at,
                },
            )

        assert request.method == "PUT"
        assert request.url.path == "/api/v1/integration/category/schema-proposal"
        assert json.loads(request.content) == {
            "schema": schema,
            "expected_active_version": 3,
        }
        if status == 204:
            return httpx.Response(204)
        if status == 409:
            return httpx.Response(
                409,
                json={
                    "code": code,
                    "detail": "Server details for diagnostics",
                    "params": {"active_schema_version": 4},
                },
            )
        return httpx.Response(
            200,
            json={
                "id": "11111111-1111-4111-8111-111111111111",
                "base_version": 3,
                "proposed_schema": schema,
                "submitted_at": published_at,
                "integration_name": "NJU",
            },
        )

    _mock_ledger(monkeypatch, handler)
    monkeypatch.setattr("sys.argv", ["oblidog-integrations", "nju", "--propose-schema"])

    if status == 404 or code == "category_schema_conflict":
        with pytest.raises(SystemExit) as error:
            cli.main()
        assert expected_text in str(error.value)
        assert "Server details" not in str(error.value)
    else:
        cli.main()
        assert expected_text in capsys.readouterr().out

    assert calls == expected_calls


def test_schema_actions_cannot_be_combined(monkeypatch, capsys) -> None:
    monkeypatch.setattr(cli, "configure_logging", lambda: None)
    monkeypatch.setattr(
        "sys.argv",
        ["oblidog-integrations", "nju", "--propose-schema", "--register-schema"],
    )

    with pytest.raises(SystemExit) as error:
        cli.main()

    assert error.value.code == 2
    assert "not allowed with argument" in capsys.readouterr().err
