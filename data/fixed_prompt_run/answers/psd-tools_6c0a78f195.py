"""Regression tests for CVE-2026-27809 (malformed compressed channel data)."""

import io
import struct
import warnings
import zlib

import pytest

import psd_tools.compression as compression
from psd_tools import PSDImage
from psd_tools.compression import rle
from psd_tools.constants import ColorMode, Compression
from psd_tools.psd.header import FileHeader
from psd_tools.psd.image_data import ImageData
from psd_tools.psd.layer_and_mask import ChannelData

WIDTH, HEIGHT = 4, 2
BLACK = bytes(WIDTH * HEIGHT)

# A valid PackBits row of four bytes, and rows that break the row limits.
GOOD_ROW = b"\x03\x01\x02\x03\x04"
LITERAL_OVERRUN_ROW = b"\x07\x01\x02\x03\x04\x05\x06\x07\x08"
REPEAT_OVERRUN_ROW = b"\x81\x09"  # 128 copies of one byte
TRUNCATED_LITERAL_ROW = b"\x03\x01"  # four bytes declared, one present
SINGLE_BYTE_ROW = b"\x05"  # a lone run header

# The table of row lengths is cut in the middle of an entry, so that
# decode_rle() itself raises ValueError whatever the row decoder does.
BROKEN_ROW_TABLE = b"\x00"


def _rle(rows, version=1):
    fmt = ">H" if version == 1 else ">I"
    return b"".join(struct.pack(fmt, len(r)) for r in rows) + b"".join(rows)


def _decompress(data, method, width=WIDTH, height=HEIGHT, depth=8, version=1):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return compression.decompress(data, method, width, height, depth, version)


def test_literal_run_past_row_size_does_not_raise():
    data = _rle([LITERAL_OVERRUN_ROW, GOOD_ROW])
    assert len(_decompress(data, Compression.RLE)) == WIDTH * HEIGHT


def test_repeat_run_past_row_size_does_not_raise():
    data = _rle([REPEAT_OVERRUN_ROW, GOOD_ROW])
    assert len(_decompress(data, Compression.RLE)) == WIDTH * HEIGHT


def test_truncated_literal_run_does_not_raise():
    data = _rle([GOOD_ROW, TRUNCATED_LITERAL_ROW])
    assert len(_decompress(data, Compression.RLE)) == WIDTH * HEIGHT


def test_single_byte_row_does_not_raise():
    data = _rle([SINGLE_BYTE_ROW, GOOD_ROW])
    assert len(_decompress(data, Compression.RLE)) == WIDTH * HEIGHT


def test_literal_overrun_in_psb_version_does_not_raise():
    data = _rle([LITERAL_OVERRUN_ROW, GOOD_ROW], version=2)
    assert len(_decompress(data, Compression.RLE, version=2)) == WIDTH * HEIGHT


def test_broken_row_table_gives_black_channel():
    assert _decompress(BROKEN_ROW_TABLE, Compression.RLE) == BLACK


def test_broken_row_table_gives_black_channel_for_32_bit():
    result = _decompress(BROKEN_ROW_TABLE, Compression.RLE, depth=32)
    assert result == bytes(WIDTH * HEIGHT * 4)


def test_value_error_from_decode_rle_is_contained(monkeypatch):
    def fail(*args, **kwargs):
        raise ValueError("Invalid RLE compression")

    monkeypatch.setattr(compression, "decode_rle", fail)
    assert _decompress(_rle([GOOD_ROW] * HEIGHT), Compression.RLE) == BLACK


def test_index_error_from_decode_rle_is_contained(monkeypatch):
    def fail(*args, **kwargs):
        raise IndexError("index out of range")

    monkeypatch.setattr(compression, "decode_rle", fail)
    assert _decompress(_rle([GOOD_ROW] * HEIGHT), Compression.RLE) == BLACK


def test_python_decoder_clips_literal_run():
    assert rle.decode(LITERAL_OVERRUN_ROW, WIDTH) == b"\x01\x02\x03\x04"


def test_python_decoder_clips_repeat_run():
    assert rle.decode(REPEAT_OVERRUN_ROW, WIDTH) == b"\x09" * WIDTH


def test_python_decoder_pads_truncated_literal_run():
    assert rle.decode(TRUNCATED_LITERAL_ROW, WIDTH) == b"\x01\x00\x00\x00"


def test_corrupt_zip_channel_gives_black_channel():
    assert _decompress(b"this is not zlib", Compression.ZIP) == BLACK


def test_corrupt_zip_with_prediction_channel_gives_black_channel():
    result = _decompress(b"this is not zlib", Compression.ZIP_WITH_PREDICTION)
    assert result == BLACK


def test_oversized_zip_channel_is_refused_and_black():
    data = zlib.compress(b"A" * 1_000_000)
    assert _decompress(data, Compression.ZIP) == BLACK


def test_width_above_format_limit_is_refused():
    # Without the limit, the black fallback would be allocated at this size.
    with pytest.raises(ValueError):
        _decompress(BROKEN_ROW_TABLE, Compression.RLE, width=300_001, height=1)


def test_height_above_format_limit_is_refused():
    with pytest.raises(ValueError):
        _decompress(BROKEN_ROW_TABLE, Compression.RLE, width=1, height=300_001)


def test_layer_channel_with_malformed_rle_is_readable():
    channel = ChannelData(compression=Compression.RLE, data=BROKEN_ROW_TABLE)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        assert channel.get_data(WIDTH, HEIGHT, 8, 1) == BLACK


def test_merged_image_data_with_malformed_rle_is_readable():
    header = FileHeader(
        channels=1,
        height=HEIGHT,
        width=WIDTH,
        depth=8,
        color_mode=ColorMode.GRAYSCALE,
    )
    image_data = ImageData(
        compression=Compression.RLE, data=_rle([LITERAL_OVERRUN_ROW, GOOD_ROW])
    )
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        planes = image_data.get_data(header)
    assert [len(plane) for plane in planes] == [WIDTH * HEIGHT]


def test_opened_file_with_malformed_rle_can_be_exported():
    source = PSDImage.new("L", (WIDTH, HEIGHT), color=255)
    source._record.image_data.compression = Compression.RLE
    source._record.image_data.data = BROKEN_ROW_TABLE
    buffer = io.BytesIO()
    source.save(buffer)
    buffer.seek(0)

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        image = PSDImage.open(buffer).topil()

    assert image is not None
    assert image.size == (WIDTH, HEIGHT)
    assert image.getextrema() == (0, 0)
