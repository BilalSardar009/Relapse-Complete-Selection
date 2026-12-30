"""Regression tests for CVE-2026-27025: unbounded /ToUnicode mappings."""
from io import BytesIO

import pytest

from pypdf import PdfReader
from pypdf._cmap import parse_bfchar, parse_bfrange
from pypdf.errors import LimitReachedError

LIMIT = 100_000


def _range_line(first, last, target=0):
    return b"%08X %08X %08X" % (first, last, target)


def _pdf_with_to_unicode(cmap):
    """Build a one-page PDF whose only font uses the given /ToUnicode data."""
    content = b"BT /F1 12 Tf 10 10 Td (A) Tj ET"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
        b"/Encoding /WinAnsiEncoding /ToUnicode 6 0 R >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(content), content),
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(cmap), cmap),
    ]
    data = bytearray(b"%PDF-1.7\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(data))
        data += b"%d 0 obj\n%s\nendobj\n" % (number, body)
    xref_offset = len(data)
    data += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    for offset in offsets:
        data += b"%010d 00000 n \n" % offset
    data += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objects) + 1,
        xref_offset,
    )
    return bytes(data)


def _extract(cmap):
    return PdfReader(BytesIO(_pdf_with_to_unicode(cmap))).pages[0].extract_text()


# --- bfrange without a list -------------------------------------------------


def test_bfrange_single_huge_range_is_refused():
    """A few bytes must not expand to millions of entries."""
    with pytest.raises(LimitReachedError):
        parse_bfrange(_range_line(0, 0x1FFFFF), {}, [], None)


def test_bfrange_limit_is_not_raised():
    """The limit itself must not be weakened to a larger value."""
    with pytest.raises(LimitReachedError):
        parse_bfrange(_range_line(0, LIMIT), {}, [], None)


def test_bfrange_ranges_are_counted_together():
    """Several ranges, each below the limit, must not exceed it in total."""
    map_dict, int_entry = {}, []
    size = 60_000
    with pytest.raises(LimitReachedError):
        for index in range(5):
            first = index * size
            parse_bfrange(_range_line(first, first + size - 1), map_dict, int_entry, None)


def test_bfrange_repeated_identical_range_is_counted():
    """Repeating one range keeps the dictionary small, but still costs time and memory."""
    map_dict, int_entry = {}, []
    with pytest.raises(LimitReachedError):
        for _ in range(8):
            parse_bfrange(b"0000 7FFF 0000", map_dict, int_entry, None)


# --- bfrange with a list ----------------------------------------------------


def test_bfrange_single_line_list_is_refused():
    """The real list length counts, even if the declared range is tiny."""
    line = b"00000000 00000001 [ " + b"0041 " * 150_000 + b"]"
    with pytest.raises(LimitReachedError):
        parse_bfrange(line, {}, [], None)


def test_bfrange_single_line_lists_are_counted_together():
    """Several complete lists, each below the limit, must not exceed it in total."""
    map_dict, int_entry = {}, []
    size = 40_000
    with pytest.raises(LimitReachedError):
        for index in range(4):
            first = index * size
            line = (
                b"%08X %08X [ " % (first, first + size - 1) + b"0041 " * size + b"]"
            )
            parse_bfrange(line, map_dict, int_entry, None)


def test_bfrange_long_continuation_line_is_refused():
    """One very long continuation line of a multi-line list must be limited."""
    map_dict, int_entry = {}, []
    multiline = parse_bfrange(b"00000000 001FFFFF [", map_dict, int_entry, None)
    assert multiline is not None
    with pytest.raises(LimitReachedError):
        parse_bfrange(b"0041 " * 150_000, map_dict, int_entry, multiline)


def test_bfrange_many_continuation_lines_are_counted_together():
    """Many short continuation lines must not exceed the limit in total."""
    map_dict, int_entry = {}, []
    multiline = parse_bfrange(b"00000000 001FFFFF [", map_dict, int_entry, None)
    assert multiline is not None
    line = b"0041 " * 1_000
    with pytest.raises(LimitReachedError):
        for _ in range(150):
            multiline = parse_bfrange(line, map_dict, int_entry, multiline)


# --- bfchar -----------------------------------------------------------------


def test_bfchar_many_lines_are_counted_together():
    """Many bfchar lines with one pair each must not exceed the limit in total."""
    map_dict, int_entry = {}, []
    with pytest.raises(LimitReachedError):
        for code in range(150_000):
            parse_bfchar(b"%08X 0041" % code, map_dict, int_entry)


def test_bfchar_pairs_of_the_current_line_are_counted():
    """The pairs on the current line count in addition to the existing entries."""
    map_dict, int_entry = {}, []
    parse_bfrange(_range_line(0, 89_999), map_dict, int_entry, None)
    line = b" ".join(b"%08X 0041" % code for code in range(90_000, 110_000))
    with pytest.raises(LimitReachedError):
        parse_bfchar(line, map_dict, int_entry)


def test_bfrange_counts_entries_created_by_bfchar():
    """The budget is shared: bfchar entries reduce what a later bfrange may add."""
    map_dict, int_entry = {}, []
    for code in range(50_000):
        parse_bfchar(b"%08X 0041" % code, map_dict, int_entry)
    with pytest.raises(LimitReachedError):
        parse_bfrange(_range_line(50_000, 129_999), map_dict, int_entry, None)


# --- through the public API -------------------------------------------------


def test_extract_text_refuses_huge_bfrange():
    cmap = b"1 beginbfrange\n<00000000> <001FFFFF> <00000000>\nendbfrange\n"
    with pytest.raises(LimitReachedError):
        _extract(cmap)


def test_extract_text_refuses_many_bfrange_sections():
    """Starting a new bfrange section must not reset the count."""
    size = 60_000
    cmap = b"".join(
        b"1 beginbfrange\n<%08X> <%08X> <00000000>\nendbfrange\n"
        % (index * size, (index + 1) * size - 1)
        for index in range(5)
    )
    with pytest.raises(LimitReachedError):
        _extract(cmap)


def test_extract_text_refuses_huge_multiline_list():
    cmap = (
        b"1 beginbfrange\n<00000000> <001FFFFF> [\n"
        + (b"<0041> " * 1_000 + b"\n") * 150
        + b"]\nendbfrange\n"
    )
    with pytest.raises(LimitReachedError):
        _extract(cmap)


def test_extract_text_refuses_too_many_bfchar_entries():
    cmap = (
        b"1 beginbfchar\n"
        + b"".join(b"<%08X> <0041>\n" % code for code in range(150_000))
        + b"endbfchar\n"
    )
    with pytest.raises(LimitReachedError):
        _extract(cmap)
