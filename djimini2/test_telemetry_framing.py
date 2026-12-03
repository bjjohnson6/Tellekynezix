# test_telemetry_framing.py
"""Unit test suite for dji_usb_telemetry.py.

Validates DUML frame generation, CRC8 header validation, CRC16 payload verification,
and sliding buffer recovery against packet fragmentation, corruption, and noise.
"""

import struct
import pytest

from dji_usb_telemetry import (
    MAGIC_BYTE,
    DJITelemetryProtocol,
    calc_crc8,
    calc_crc16,
    parse_duml_frame,
)


def build_valid_duml_frame(
    sender_id: int = 0x03,
    receiver_id: int = 0x06,
    seq_num: int = 100,
    cmd_type: int = 0x40,
    cmd_set: int = 0x03,
    cmd_id: int = 0x02,
    payload: bytes = b"\x01\x02\x03\x04",
    version: int = 1,
) -> bytes:
    """Constructs a fully compliant binary DUML frame with valid CRC8 and CRC16."""
    total_len = 13 + len(payload)
    length_ver = (total_len & 0x3FF) | ((version & 0x3F) << 10)

    hdr_prefix = struct.pack("<BH", MAGIC_BYTE, length_ver)
    crc8 = calc_crc8(hdr_prefix)

    body = struct.pack(
        "<BBHBBB",
        sender_id,
        receiver_id,
        seq_num,
        cmd_type,
        cmd_set,
        cmd_id,
    ) + payload

    pre_frame = hdr_prefix + bytes([crc8]) + body
    crc16 = calc_crc16(pre_frame)

    return pre_frame + struct.pack("<H", crc16)


# ---------------------------------------------------------------------------
# 1. Checksum Arithmetic Tests
# ---------------------------------------------------------------------------

def test_crc8_consistency():
    prefix = bytes([0x55, 0x11, 0x04])
    crc8_val = calc_crc8(prefix)
    assert isinstance(crc8_val, int)
    assert 0 <= crc8_val <= 0xFF
    assert calc_crc8(prefix) == crc8_val


def test_crc16_consistency():
    data = b"\x55\x11\x04\x3a\x03\x06\x01\x00\x40\x03\x02\xaa\xbb"
    crc16_val = calc_crc16(data)
    assert isinstance(crc16_val, int)
    assert 0 <= crc16_val <= 0xFFFF
    assert calc_crc16(data) == crc16_val


# ---------------------------------------------------------------------------
# 2. CRC Rejection Tests
# ---------------------------------------------------------------------------

def test_crc8_corruption_rejection():
    valid_frame = build_valid_duml_frame()
    corrupted_hdr = bytearray(valid_frame)
    corrupted_hdr[3] ^= 0xFF

    received = []
    protocol = DJITelemetryProtocol(on_frame_callback=received.append)
    protocol.data_received(bytes(corrupted_hdr))

    assert len(received) == 0


def test_crc16_corruption_rejection():
    valid_frame = build_valid_duml_frame(payload=b"\xde\xad\xbe\xef")
    corrupted_payload = bytearray(valid_frame)
    corrupted_payload[12] ^= 0xFF

    parsed = parse_duml_frame(bytes(corrupted_payload))
    assert parsed is None


# ---------------------------------------------------------------------------
# 3. Sliding Buffer & Framing Recovery Tests
# ---------------------------------------------------------------------------

def test_sliding_buffer_noise_recovery():
    valid_frame = build_valid_duml_frame(seq_num=42, payload=b"\xca\xfe")
    garbage_bytes = b"\x12\x34\x99\x54\x00\xff\xee"

    received = []
    protocol = DJITelemetryProtocol(on_frame_callback=received.append)
    protocol.data_received(garbage_bytes + valid_frame)

    assert len(received) == 1
    assert received[0].seq_num == 42
    assert received[0].payload == b"\xca\xfe"
    assert len(protocol.buffer) == 0


def test_frame_fragmentation_across_chunks():
    valid_frame = build_valid_duml_frame(seq_num=505, payload=b"TELEMETRY_DATA_CHUNK")

    received = []
    protocol = DJITelemetryProtocol(on_frame_callback=received.append)

    chunk1 = valid_frame[:5]
    chunk2 = valid_frame[5:15]
    chunk3 = valid_frame[15:]

    protocol.data_received(chunk1)
    assert len(received) == 0

    protocol.data_received(chunk2)
    assert len(received) == 0

    protocol.data_received(chunk3)
    assert len(received) == 1
    assert received[0].seq_num == 505
    assert received[0].payload == b"TELEMETRY_DATA_CHUNK"
    assert len(protocol.buffer) == 0


def test_back_to_back_frames():
    frame1 = build_valid_duml_frame(seq_num=1, payload=b"PACKET_ONE")
    frame2 = build_valid_duml_frame(seq_num=2, payload=b"PACKET_TWO")
    frame3 = build_valid_duml_frame(seq_num=3, payload=b"PACKET_THREE")

    received = []
    protocol = DJITelemetryProtocol(on_frame_callback=received.append)
    protocol.data_received(frame1 + frame2 + frame3)

    assert len(received) == 3
    assert [f.seq_num for f in received] == [1, 2, 3]
    assert [f.payload for f in received] == [b"PACKET_ONE", b"PACKET_TWO", b"PACKET_THREE"]
    assert len(protocol.buffer) == 0


def test_false_magic_byte_recovery():
    noise_with_false_magic = b"\x00\x55\x05\x00\x99\x11"
    valid_frame = build_valid_duml_frame(seq_num=999, payload=b"RECOVERED")

    received = []
    protocol = DJITelemetryProtocol(on_frame_callback=received.append)
    protocol.data_received(noise_with_false_magic + valid_frame)

    assert len(received) == 1
    assert received[0].seq_num == 999
    assert received[0].payload == b"RECOVERED"
