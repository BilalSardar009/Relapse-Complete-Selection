"""Regression tests for CVE-2026-22612.

Imports from the builtins modules must appear in the AST that fickling builds
from a pickle. Without them the safety analysis cannot see calls such as
``__import__`` or ``getattr`` and rates a malicious pickle as LIKELY_SAFE.

The pickles are only analysed statically. The single test that goes through the
loader uses a payload that could at most create a directory below tmp_path.
"""

import ast
import io

import pytest

from fickling.analysis import Severity, check_safety
from fickling.exception import UnsafeFileError
from fickling.fickle import Pickled
from fickling.loader import load

TUPLE_OPCODES = {1: b"\x85", 2: b"\x86", 3: b"\x87"}


def _string(value):
    return b"S" + repr(value).encode("ascii") + b"\n"


def _short_unicode(value):
    data = value.encode("ascii")
    return b"\x8c" + bytes([len(data)]) + data


def _call_global(module, name, args):
    return (
        f"c{module}\n{name}\n".encode("ascii") + b"".join(args) + TUPLE_OPCODES[len(args)] + b"R"
    )


def _call_stack_global(module, name, args):
    return (
        _short_unicode(module)
        + _short_unicode(name)
        + b"\x93"
        + b"".join(args)
        + TUPLE_OPCODES[len(args)]
        + b"R"
    )


def _call_inst(module, name, args):
    return b"(" + b"".join(args) + f"i{module}\n{name}\n".encode("ascii")


def _finish_using(memo_id):
    """Use the memoized value in a BUILD so that no variable is reported as unused."""
    get = f"g{memo_id}\n".encode("ascii")
    return get + b"}" + _string("state") + get + b"s" + b"b" + b"."


def _chain(call, module, function="getcwdb", argument="unused"):
    """getattr(__import__('os'), function)(argument), importing only from `module`."""
    return (
        call(module, "__import__", [_string("os")])
        + b"p0\n0"
        + call(module, "getattr", [b"g0\n", _string(function)])
        + b"p1\n0"
        + b"g1\n"
        + _string(argument)
        + b"\x85R"
        + b"p2\n0"
        + _finish_using(2)
    )


def _single_call(name, *args):
    """One call of a function from builtins whose result is kept alive."""
    return (
        _call_global("builtins", name, [_string(a) for a in args]) + b"p0\n0" + _finish_using(0)
    )


def _imported(pickled):
    return {
        (node.module, alias.name)
        for node in ast.walk(pickled.ast)
        if isinstance(node, ast.ImportFrom)
        for alias in node.names
    }


def _assert_detected(payload, *expected_imports):
    pickled = Pickled.load(payload)
    missing = set(expected_imports) - _imported(pickled)
    assert not missing, f"imports hidden from the analysis: {missing}"
    assert check_safety(pickled).severity != Severity.LIKELY_SAFE


def _assert_chain_detected(call, module):
    _assert_detected(_chain(call, module), (module, "__import__"), (module, "getattr"))


def test_advisory_payload_is_not_likely_safe():
    payload = (
        b"cbuiltins\n__import__\nS'os'\n\x85Rp0\n0"
        b"cbuiltins\ngetattr\ng0\nS'system'\n\x86Rp1\n0"
        b"g1\nS'true'\n\x85Rp2\n0"
        b"cbuiltins\nException\n)Rp3\n"
        b"}S'rce_status'\ng2\nsb."
    )
    assert check_safety(Pickled.load(payload)).severity != Severity.LIKELY_SAFE


def test_global_opcode_with_builtins():
    _assert_chain_detected(_call_global, "builtins")


def test_global_opcode_with_python2_builtin():
    _assert_chain_detected(_call_global, "__builtin__")


def test_global_opcode_with_dunder_builtins():
    _assert_chain_detected(_call_global, "__builtins__")


def test_stack_global_opcode_with_builtins():
    _assert_chain_detected(_call_stack_global, "builtins")


def test_stack_global_opcode_with_python2_builtin():
    _assert_chain_detected(_call_stack_global, "__builtin__")


def test_stack_global_opcode_with_dunder_builtins():
    _assert_chain_detected(_call_stack_global, "__builtins__")


def test_inst_opcode_with_builtins():
    _assert_chain_detected(_call_inst, "builtins")


def test_inst_opcode_with_python2_builtin():
    _assert_chain_detected(_call_inst, "__builtin__")


def test_inst_opcode_with_dunder_builtins():
    _assert_chain_detected(_call_inst, "__builtins__")


def test_dunder_import_alone_is_detected():
    _assert_detected(_single_call("__import__", "os"), ("builtins", "__import__"))


def test_getattr_alone_is_detected():
    _assert_detected(_single_call("getattr", "text", "upper"), ("builtins", "getattr"))


def test_eval_import_is_visible():
    _assert_detected(_single_call("eval", "1"), ("builtins", "eval"))


def test_exec_import_is_visible():
    _assert_detected(_single_call("exec", "pass"), ("builtins", "exec"))


def test_compile_import_is_visible():
    _assert_detected(_single_call("compile", "1", "name", "eval"), ("builtins", "compile"))


def test_open_import_is_visible():
    _assert_detected(_single_call("open", "unused"), ("builtins", "open"))


def test_dangerous_builtin_returned_without_a_call_is_detected():
    _assert_detected(b"cbuiltins\neval\n.", ("builtins", "eval"))


def test_dangerous_builtin_after_harmless_builtin_is_visible():
    payload = b"cbuiltins\ndict\n0" + _single_call("getattr", "text", "upper")
    _assert_detected(payload, ("builtins", "getattr"))


def test_unsafe_imports_reports_builtins():
    pickled = Pickled.load(_chain(_call_global, "builtins"))
    assert "builtins" in {node.module for node in pickled.unsafe_imports()}


def test_loader_refuses_builtins_chain_before_it_runs(tmp_path):
    marker = tmp_path / "marker"
    payload = _chain(_call_global, "builtins", function="mkdir", argument=str(marker))
    with pytest.raises(UnsafeFileError):
        load(io.BytesIO(payload))
    assert not marker.exists()
