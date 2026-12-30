"""Regression tests for gadget modules that picklescan must report as dangerous.

The pickles are assembled by hand and are only ever scanned, never loaded.
"""

import io
import zipfile

from picklescan.scanner import SafetyLevel, scan_file_path, scan_pickle_bytes


def _global_pickle(module, name):
    """Protocol 2 pickle that imports module.name (GLOBAL) and calls it without arguments."""
    return b"\x80\x02c" + module.encode() + b"\n" + name.encode() + b"\n)R."


def _stack_global_pickle(module, name):
    """Protocol 4 pickle that imports module.name (STACK_GLOBAL) and calls it without arguments."""

    def text(value):
        raw = value.encode()
        return b"\x8c" + bytes([len(raw)]) + raw + b"\x94"

    return b"\x80\x04" + text(module) + text(name) + b"\x93\x94)R."


def _assert_dangerous(result, module, name):
    levels = {(g.module, g.name): g.safety for g in result.globals}
    assert levels == {(module, name): SafetyLevel.Dangerous}
    assert result.issues_count == 1
    assert result.infected_files == 1


def _check(module, name, build=_global_pickle):
    result = scan_pickle_bytes(io.BytesIO(build(module, name)), "test.pkl")
    _assert_dangerous(result, module, name)


# --- ctypes (CVE-2025-71323) ---


def test_ctypes_windll_library_loading_is_dangerous():
    _check("ctypes", "WinDLL")


def test_ctypes_cdll_library_loading_is_dangerous():
    _check("ctypes", "CDLL")


def test_ctypes_raw_memory_access_is_dangerous():
    _check("ctypes", "memmove")


def test_ctypes_submodule_is_dangerous():
    _check("ctypes.util", "find_library")


# --- numpy.f2py (CVE-2025-71339, CVE-2025-71365) ---


def test_f2py_crackfortran_eval_length_is_dangerous():
    _check("numpy.f2py.crackfortran", "_eval_length")


def test_f2py_crackfortran_myeval_is_dangerous():
    _check("numpy.f2py.crackfortran", "myeval")


def test_f2py_crackfortran_getlincoef_is_dangerous():
    _check("numpy.f2py.crackfortran", "getlincoef")


def test_f2py_other_submodule_is_dangerous():
    # The whole package is blocked, not only crackfortran.
    _check("numpy.f2py.diagnose", "run_command")


def test_f2py_package_itself_is_dangerous():
    _check("numpy.f2py", "compile")


def test_f2py_deeply_nested_submodule_is_dangerous():
    # The blocked parent is neither the top-level package nor the direct parent.
    _check("numpy.f2py._backends._meson", "MesonBackend")


# --- operator and pydoc (CVE-2025-71320, CVE-2025-71323) ---


def test_operator_methodcaller_is_dangerous():
    _check("operator", "methodcaller")


def test_operator_itemgetter_is_dangerous():
    _check("operator", "itemgetter")


def test_operator_attrgetter_is_still_dangerous():
    _check("operator", "attrgetter")


def test_pydoc_locate_is_dangerous():
    _check("pydoc", "locate", build=_stack_global_pickle)


def test_pydoc_importfile_is_dangerous():
    # The whole module is blocked, not only the functions named in the advisory.
    _check("pydoc", "importfile")


def test_pydoc_pipepager_is_still_dangerous():
    _check("pydoc", "pipepager")


# --- pty (CVE-2025-71322) ---


def test_pty_spawn_in_zip_archive_is_dangerous(tmp_path):
    # Same opcodes as the advisory: MARK, GLOBAL, argument list, OBJ.
    command = b"true"
    payload = b"\x80\x04(cpty\nspawn\n]\x8c" + bytes([len(command)]) + command + b"ao."
    archive = tmp_path / "model.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("archive/data.pkl", payload)

    _assert_dangerous(scan_file_path(str(archive)), "pty", "spawn")


def test_pty_other_function_is_dangerous():
    _check("pty", "fork")


# --- distutils.file_util (CVE-2025-71321) ---


def test_distutils_write_file_is_dangerous():
    _check("distutils.file_util", "write_file")


def test_distutils_copy_file_is_dangerous():
    _check("distutils.file_util", "copy_file")
