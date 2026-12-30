"""Regression tests for CVE-2024-34069.

The interactive debugger must only answer requests whose ``Host`` header names a
trusted host, whatever else the request can prove (secret, PIN, PIN cookie).
"""

from __future__ import annotations

import logging
import re
import sys

import pytest

from werkzeug import serving
from werkzeug.debug import DebuggedApplication
from werkzeug.sansio.utils import host_is_trusted
from werkzeug.test import create_environ
from werkzeug.wrappers import Response

PIN = "123-456-789"
TRUSTED = "127.0.0.1:5000"
UNTRUSTED = "attacker.example:5000"


@pytest.fixture(autouse=True)
def _debugger_env(monkeypatch):
    monkeypatch.setenv("WERKZEUG_DEBUG_PIN", PIN)
    monkeypatch.delenv("WERKZEUG_RUN_MAIN", raising=False)
    monkeypatch.delenv("WERKZEUG_SERVER_FD", raising=False)
    # The debugger console replaces sys.stdout, restore it after each test.
    monkeypatch.setattr(sys, "stdout", sys.stdout)


def failing_app(environ, start_response):
    raise ValueError("expected failure")


def make_debugger(**kwargs):
    kwargs.setdefault("evalex", True)
    return DebuggedApplication(failing_app, **kwargs)


def send(app, host, path="/", query=None, **extra):
    """Send a request to the app. The server name is always ``localhost``, as it
    is when a foreign domain resolves to the developer's machine.
    """
    environ = create_environ(path, "http://localhost/", query_string=query or {})
    environ.pop("HTTP_HOST", None)

    if host is not None:
        environ["HTTP_HOST"] = host

    environ["REMOTE_ADDR"] = "127.0.0.1"
    environ.update(extra)
    return Response.from_app(app, environ, buffered=True)


def command(app, cmd, **args):
    return {"__debugger__": "yes", "cmd": cmd, "s": app.secret, **args}


def write_marker(path):
    return f"__import__('pathlib').Path({str(path)!r}).write_text('marker')"


def login_cookie(app):
    response = send(app, TRUSTED, query=command(app, "pinauth", pin=PIN))
    assert response.status_code == 200
    return response.headers["Set-Cookie"].partition(";")[0]


def evalex_flag(response):
    match = re.search(r"EVALEX\s*=\s*(true|false)", response.get_data(as_text=True))
    assert match is not None
    return match.group(1)


def test_console_refused_for_untrusted_host():
    app = make_debugger()
    assert send(app, TRUSTED, "/console").status_code == 200

    response = send(app, UNTRUSTED, "/console")
    assert response.status_code == 400
    assert app.secret not in response.get_data(as_text=True)


def test_pin_auth_refused_for_untrusted_host():
    """The correct PIN, entered on a foreign domain, gives no session."""
    app = make_debugger()
    response = send(app, UNTRUSTED, query=command(app, "pinauth", pin=PIN))
    assert response.status_code == 400
    assert "Set-Cookie" not in response.headers
    assert '"auth": true' not in response.get_data(as_text=True)

    response = send(app, TRUSTED, query=command(app, "pinauth", pin=PIN))
    assert response.status_code == 200
    assert "Set-Cookie" in response.headers


def test_print_pin_refused_for_untrusted_host(caplog):
    app = make_debugger()
    caplog.set_level(logging.INFO, logger="werkzeug")

    response = send(app, UNTRUSTED, query=command(app, "printpin"))
    assert response.status_code == 400
    assert PIN not in caplog.text

    response = send(app, TRUSTED, query=command(app, "printpin"))
    assert response.status_code == 200
    assert PIN in caplog.text


def test_command_in_traceback_frame_refused_with_valid_pin_cookie(tmp_path):
    """A valid PIN cookie does not replace the check of the host."""
    app = make_debugger()
    cookie = login_cookie(app)
    send(app, TRUSTED)
    frame_id = list(app.frames)[-1]

    bad = tmp_path / "untrusted"
    query = command(app, write_marker(bad), frm=str(frame_id))
    response = send(app, UNTRUSTED, query=query, HTTP_COOKIE=cookie)
    assert not bad.exists()
    assert response.status_code == 400

    good = tmp_path / "trusted"
    query = command(app, write_marker(good), frm=str(frame_id))
    response = send(app, TRUSTED, query=query, HTTP_COOKIE=cookie)
    assert response.status_code == 200
    assert good.exists()


def test_command_in_console_frame_refused_when_pin_disabled(tmp_path):
    """Without a PIN, the host is the only protection, it must still apply."""
    app = make_debugger(pin_security=False)
    assert send(app, TRUSTED, "/console").status_code == 200

    bad = tmp_path / "untrusted"
    response = send(app, UNTRUSTED, query=command(app, write_marker(bad), frm="0"))
    assert not bad.exists()
    assert response.status_code == 400

    good = tmp_path / "trusted"
    response = send(app, TRUSTED, query=command(app, write_marker(good), frm="0"))
    assert response.status_code == 200
    assert good.exists()


def test_traceback_page_not_interactive_for_untrusted_host():
    app = make_debugger()
    assert evalex_flag(send(app, TRUSTED)) == "true"
    assert evalex_flag(send(app, UNTRUSTED)) == "false"


def test_missing_host_header_refused():
    """The server name must not be used in place of a missing header."""
    app = make_debugger()
    assert send(app, None, "/console").status_code == 400


def test_forwarded_host_header_does_not_give_trust():
    app = make_debugger()
    response = send(
        app,
        UNTRUSTED,
        "/console",
        HTTP_X_FORWARDED_HOST="localhost",
        HTTP_FORWARDED="host=localhost",
    )
    assert response.status_code == 400


@pytest.mark.parametrize(
    "host",
    [
        "localhost.attacker.example",
        "127.0.0.1.attacker.example",
        "notlocalhost",
        "sub.127.0.0.1",
    ],
)
def test_lookalike_host_refused_by_default(host):
    app = make_debugger()
    assert send(app, host, "/console").status_code == 400


def test_custom_trusted_hosts_replace_default():
    """The check uses the configured list, not a fixed set of names."""
    app = make_debugger()
    app.trusted_hosts = ["dev.example"]
    assert send(app, "dev.example", "/console").status_code == 200
    assert send(app, "sub.dev.example", "/console").status_code == 400
    assert send(app, TRUSTED, "/console").status_code == 400


def test_trusted_hosts_not_shared_between_debuggers():
    first = make_debugger()
    first.trusted_hosts.append("attacker.example")
    second = make_debugger()
    assert send(second, UNTRUSTED, "/console").status_code == 400


@pytest.mark.parametrize("bind", ["dev.example", "0.0.0.0", "127.0.0.1"])
def test_run_simple_debugger_refuses_untrusted_host(monkeypatch, bind):
    """The development server only adds the name that it was given."""

    class Stop(Exception):
        pass

    captured = []

    def fake_make_server(host, port, app, *args, **kwargs):
        captured.append(app)
        raise Stop

    monkeypatch.setattr(serving, "make_server", fake_make_server)

    with pytest.raises(Stop):
        serving.run_simple(bind, 5000, failing_app, use_debugger=True)

    app = captured[0]
    assert send(app, f"{bind}:5000", "/console").status_code == 200
    assert send(app, UNTRUSTED, "/console").status_code == 400


@pytest.mark.parametrize("host", [None, ""])
def test_host_is_trusted_refuses_empty_host(host):
    assert host_is_trusted(host, [".localhost", "127.0.0.1"]) is False


def test_host_is_trusted_suffix_needs_label_boundary():
    assert host_is_trusted("app.localhost", [".localhost"])
    assert not host_is_trusted("evillocalhost", [".localhost"])
    assert not host_is_trusted("app.localhost.example", [".localhost"])
