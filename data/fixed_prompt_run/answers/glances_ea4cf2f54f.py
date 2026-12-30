"""Regression tests for CVE-2026-62982.

Shell operators in nested values (for example a process cmdline, which is a
list) must never reach secure_popen through an action command template.
"""

import pytest

pytest.importorskip("chevron")

from glances import actions as actions_module  # noqa: E402
from glances.actions import GlancesActions, _sanitize_mustache_dict  # noqa: E402

OPERATORS = ("&&", "|", ">>", ">")


class _FinishedTimer:
    """Replace the start-up timer, so that an action runs at once."""

    def finished(self):
        return True


def _new_actions():
    actions = GlancesActions()
    actions.start_timer = _FinishedTimer()
    return actions


def _run(template, stats):
    """Run one action through the real chain: sanitize, render, secure_popen."""
    _new_actions().run("processlist", "CRITICAL", [template], False, mustache_dict=stats)


def _rendered(monkeypatch, templates, stats):
    """Return the command lines given to secure_popen, without running them."""
    calls = []

    def fake_popen(cmd, *args, **kwargs):
        calls.append(cmd)
        return ""

    monkeypatch.setattr(actions_module, "secure_popen", fake_popen)
    _new_actions().run("processlist", "CRITICAL", templates, False, mustache_dict=stats)
    assert len(calls) == len(templates)
    return calls


def _assert_no_operator(text):
    for operator in OPERATORS:
        assert operator not in text


# --- Real chain, with a marker file as the only effect ----------------------


def test_pipe_in_cmdline_list_does_not_start_a_process(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    marker = tmp_path / "marker"
    _run(
        "echo ALERT {{#cmdline}}{{.}} {{/cmdline}}",
        {"name": "x", "cmdline": ["x", f"|touch {marker}", "#"]},
    )
    assert not marker.exists()


def test_pipe_in_nested_dict_does_not_start_a_process(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    marker = tmp_path / "marker"
    _run(
        "echo ALERT {{#info}}{{label}}{{/info}}",
        {"info": {"label": f"x |touch {marker}"}},
    )
    assert not marker.exists()


def test_and_operator_in_unescaped_cmdline_does_not_start_a_process(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    marker = tmp_path / "marker"
    _run(
        "echo ALERT {{#cmdline}}{{{.}}} {{/cmdline}}",
        {"cmdline": ["x", f"&& touch {marker}"]},
    )
    assert not marker.exists()


def test_redirection_in_unescaped_cmdline_does_not_write_a_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    marker = tmp_path / "marker"
    _run(
        "echo ALERT {{#cmdline}}{{{.}}} {{/cmdline}}",
        {"cmdline": ["x", f"> {marker}"]},
    )
    assert not marker.exists()


def test_pipe_in_top_level_string_does_not_start_a_process(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    marker = tmp_path / "marker"
    _run("echo ALERT {{name}}", {"name": f"x |touch {marker}"})
    assert not marker.exists()


# --- Command line given to secure_popen -------------------------------------


def test_whole_list_rendered_without_section_has_no_pipe(monkeypatch):
    (cmd,) = _rendered(monkeypatch, ["echo {{cmdline}}"], {"cmdline": ["x", "|touch marker"]})
    assert "touch marker" in cmd
    assert "|" not in cmd


def test_dotted_access_to_nested_dict_has_no_pipe(monkeypatch):
    (cmd,) = _rendered(monkeypatch, ["echo {{info.label}}"], {"info": {"label": "x|touch marker"}})
    assert "touch marker" in cmd
    assert "|" not in cmd


def test_list_of_dicts_has_no_pipe(monkeypatch):
    (cmd,) = _rendered(
        monkeypatch,
        ["echo {{#items}}{{label}} {{/items}}"],
        {"items": [{"label": "x"}, {"label": "y|touch marker"}]},
    )
    assert "touch marker" in cmd
    assert "|" not in cmd


def test_dict_holding_a_list_has_no_pipe(monkeypatch):
    (cmd,) = _rendered(
        monkeypatch,
        ["echo {{#proc}}{{#args}}{{.}} {{/args}}{{/proc}}"],
        {"proc": {"args": ["x", "|touch marker"]}},
    )
    assert "touch marker" in cmd
    assert "|" not in cmd


def test_every_command_of_an_action_is_sanitized(monkeypatch):
    template = "echo {{#cmdline}}{{.}} {{/cmdline}}"
    commands = _rendered(
        monkeypatch,
        [template, template, template],
        {"cmdline": ["x", "|touch marker"]},
    )
    for cmd in commands:
        assert "touch marker" in cmd
        assert "|" not in cmd


# --- Sanitizer --------------------------------------------------------------


@pytest.mark.parametrize("operator", OPERATORS)
def test_each_operator_is_removed_in_a_list(operator):
    safe = _sanitize_mustache_dict({"cmdline": ["x", f"a{operator}b"]})
    assert safe["cmdline"][0] == "x"
    _assert_no_operator(safe["cmdline"][1])


@pytest.mark.parametrize("operator", OPERATORS)
def test_each_operator_is_removed_in_a_nested_dict(operator):
    safe = _sanitize_mustache_dict({"info": {"label": f"a{operator}b"}})
    _assert_no_operator(safe["info"]["label"])


@pytest.mark.parametrize("operator", OPERATORS)
def test_each_operator_is_removed_in_a_top_level_string(operator):
    safe = _sanitize_mustache_dict({"name": f"a{operator}b"})
    _assert_no_operator(safe["name"])


def test_operators_are_removed_in_a_tuple():
    safe = _sanitize_mustache_dict({"cmdline": ("x", "a|b", "a&&b", "a>b")})
    assert len(safe["cmdline"]) == 4
    for item in safe["cmdline"]:
        _assert_no_operator(item)


def test_operators_are_removed_in_a_list_inside_a_list():
    safe = _sanitize_mustache_dict({"groups": [["x"], ["y", "a|b"]]})
    _assert_no_operator(safe["groups"][1][1])


def test_operators_are_removed_at_a_deep_level():
    safe = _sanitize_mustache_dict({"a": {"b": [{"c": ({"d": ["x", "a|b&&c>d"]},)}]}})
    _assert_no_operator(safe["a"]["b"][0]["c"][0]["d"][1])


def test_every_element_of_a_list_is_sanitized():
    safe = _sanitize_mustache_dict({"cmdline": ["|a", "b", "c|d", None, 3, "e|"]})
    texts = [item for item in safe["cmdline"] if isinstance(item, str)]
    assert len(texts) == 4
    for text in texts:
        _assert_no_operator(text)


def test_every_occurrence_in_a_nested_string_is_removed():
    safe = _sanitize_mustache_dict({"cmdline": ["a|b|c||d&&e&&f>g>>h>i"]})
    _assert_no_operator(safe["cmdline"][0])


def test_nested_values_are_sanitized_under_any_key():
    keys = ("cmdline", "name", "mounts", "networks", "custom_field")
    safe = _sanitize_mustache_dict({key: ["x|y"] for key in keys})
    for key in keys:
        _assert_no_operator(safe[key][0])
