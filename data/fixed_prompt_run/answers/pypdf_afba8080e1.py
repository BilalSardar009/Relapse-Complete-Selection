"""Regression tests for CVE-2026-71870: oversized values in /ToUnicode bfrange sections."""
import tracemalloc
from io import BytesIO

import pytest

from pypdf import PdfReader, PdfWriter
from pypdf._cmap import parse_bfrange
from pypdf.errors import LimitReachedError
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

# Fixed sizes on purpose: the tests must notice when the limits of the package are raised.
LONG_CODE_DIGITS = 20  # 10 bytes, while real source codes use 1-4 bytes.
LONG_STRING_DIGITS = 1028  # 514 bytes.
MEMORY_LIMIT = 2_000_000


def _hex(value: int, digits: int) -> bytes:
    return b"%0*X" % (digits, value)


def _parse(line: bytes, multiline_rg=None, code_bytes: int = 1):
    map_dict = {-1: code_bytes}
    int_entry = []
    result = parse_bfrange(line, map_dict, int_entry, multiline_rg)
    return result, map_dict, int_entry


def _extract_text_with_cmap(bfrange: bytes) -> str:
    """Write a PDF whose only font uses the given bfrange section and extract its text."""
    writer = PdfWriter()
    page = writer.add_blank_page(width=200, height=200)

    to_unicode = DecodedStreamObject()
    to_unicode.set_data(b"1 beginbfrange\n" + bfrange + b"\nendbfrange\n")
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
            NameObject("/ToUnicode"): writer._add_object(to_unicode),
        }
    )
    content = DecodedStreamObject()
    content.set_data(b"BT /F1 12 Tf 10 100 Td (A) Tj ET")
    page[NameObject("/Resources")] = DictionaryObject(
        {
            NameObject("/Font"): DictionaryObject(
                {NameObject("/F1"): writer._add_object(font)}
            )
        }
    )
    page[NameObject("/Contents")] = writer._add_object(content)

    buffer = BytesIO()
    writer.write(buffer)
    buffer.seek(0)
    return PdfReader(buffer).pages[0].extract_text()


def _peak_memory(line: bytes) -> int:
    """Return the peak memory for parsing the line; refusing the line is fine."""
    tracemalloc.start()
    try:
        try:
            _parse(line)
        except LimitReachedError:
            pass
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def test_oversized_range_start_is_refused():
    line = b" ".join([_hex(1, LONG_CODE_DIGITS), b"0002", b"0041"])
    with pytest.raises(LimitReachedError):
        _parse(line)


def test_oversized_range_end_is_refused():
    line = b" ".join([b"0001", _hex(2, LONG_CODE_DIGITS), b"0041"])
    with pytest.raises(LimitReachedError):
        _parse(line)


def test_oversized_range_start_is_refused_for_list():
    line = b" ".join([_hex(1, LONG_CODE_DIGITS), b"0002", b"[", b"0041", b"0042", b"]"])
    with pytest.raises(LimitReachedError):
        _parse(line)


def test_oversized_range_end_is_refused_for_open_multiline_list():
    # The code width would be kept for all the following lines.
    line = b" ".join([b"0001", _hex(2, LONG_CODE_DIGITS), b"["])
    with pytest.raises(LimitReachedError):
        _parse(line)


def test_oversized_destination_is_refused_for_plain_range():
    line = b"0001 0002 " + b"0041" * (LONG_STRING_DIGITS // 4)
    with pytest.raises(LimitReachedError):
        _parse(line)


def test_oversized_destination_is_refused_before_conversion():
    # The range is empty, thus only the check of the raw token can refuse it.
    line = b"0002 0001 " + b"0041" * (LONG_STRING_DIGITS // 4)
    with pytest.raises(LimitReachedError):
        _parse(line)


def test_repeated_destination_has_the_stricter_limit():
    # 20 bytes are allowed for a list entry, but not for a value repeated for a whole range.
    line = b"0001 0002 " + b"0041" * 10
    with pytest.raises(LimitReachedError):
        _parse(line)


def test_oversized_first_list_entry_is_refused():
    line = b"0001 0002 [ " + b"0041" * (LONG_STRING_DIGITS // 4) + b" 0042 ]"
    with pytest.raises(LimitReachedError):
        _parse(line)


def test_oversized_later_list_entry_is_refused():
    line = b"0001 0003 [ 0041 0042 " + b"0043" * (LONG_STRING_DIGITS // 4) + b" ]"
    with pytest.raises(LimitReachedError):
        _parse(line)


def test_oversized_first_entry_of_continuation_line_is_refused():
    line = b"0041" * (LONG_STRING_DIGITS // 4) + b" 0042 ]"
    with pytest.raises(LimitReachedError):
        _parse(line, multiline_rg=(1, 2), code_bytes=2)


def test_oversized_later_entry_of_continuation_line_is_refused():
    line = b"0041 0042 " + b"0043" * (LONG_STRING_DIGITS // 4)
    with pytest.raises(LimitReachedError):
        _parse(line, multiline_rg=(1, 4), code_bytes=2)


def test_memory_is_bounded_for_long_codes_in_large_range():
    # About 20 kB of input would become more than 10 MB of dictionary keys.
    line = b" ".join([_hex(0, 20_000), _hex(1_999, 20_000), b"0041"])
    assert _peak_memory(line) < MEMORY_LIMIT


def test_memory_is_bounded_for_long_destination_in_large_range():
    # About 20 kB of input would become more than 10 MB of dictionary values.
    line = b"0000 07CF " + _hex(0x41, 20_000)
    assert _peak_memory(line) < MEMORY_LIMIT


def test_memory_is_bounded_for_medium_destination_in_large_range():
    # Each value is below the limit for strings, but it is repeated 20,000 times.
    line = b"0000 4E1F " + b"0141" * 250 + b"0000"
    assert _peak_memory(line) < MEMORY_LIMIT


def test_extract_text_refuses_oversized_code():
    bfrange = b"<" + _hex(0x41, LONG_CODE_DIGITS) + b"> <" + _hex(0x42, LONG_CODE_DIGITS) + b"> <0041>"
    with pytest.raises(LimitReachedError):
        _extract_text_with_cmap(bfrange)


def test_extract_text_refuses_oversized_destination():
    bfrange = b"<41> <42> <" + b"0041" * (LONG_STRING_DIGITS // 4) + b">"
    with pytest.raises(LimitReachedError):
        _extract_text_with_cmap(bfrange)


def test_extract_text_refuses_oversized_list_entry():
    bfrange = b"<41> <42> [<0041> <" + b"0042" * (LONG_STRING_DIGITS // 4) + b">]"
    with pytest.raises(LimitReachedError):
        _extract_text_with_cmap(bfrange)


def test_extract_text_refuses_oversized_multiline_list_entry():
    bfrange = b"<41> <42> [\n<0041>\n<" + b"0042" * (LONG_STRING_DIGITS // 4) + b">\n]"
    with pytest.raises(LimitReachedError):
        _extract_text_with_cmap(bfrange)
