#!/usr/bin/env python3
"""dji_usb_telemetry.py

Asynchronous telemetry listener and DUML frame parser for DJI USB VCP/CDC interfaces.
Reads a continuous byte stream, maintains a sliding buffer, validates CRC8/CRC16,
and unpacks telemetry payloads.
"""

import asyncio
import logging
import struct
from dataclasses import dataclass
from typing import Optional

try:
    import serial_asyncio
except ImportError:
    raise ImportError("Please install pyserial-asyncio: pip install pyserial-asyncio")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("dji_telemetry")

# ----------------------------------------------------------------------
# DUML Framing Constants & CRC Verification
# ----------------------------------------------------------------------

MAGIC_BYTE = 0x55
HEADER_LEN = 3

# Standard DJI DUML CRC8 (Poly: 0x31, Init: 0x77)
CRC8_INIT = 0x77
CRC8_POLY = 0x31

# Standard DJI DUML CRC16 (CCITT Poly: 0x1021, Init: 0x3692)
CRC16_INIT = 0x3692
CRC16_POLY = 0x1021


def calc_crc8(data: bytes, init: int = CRC8_INIT) -> int:
    crc = init
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 0x80:
                crc = ((crc << 1) ^ CRC8_POLY) & 0xFF
            else:
                crc = (crc << 1) & 0xFF
    return crc


def calc_crc16(data: bytes, init: int = CRC16_INIT) -> int:
    crc = init
    for byte in data:
        crc ^= (byte << 8)
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ CRC16_POLY) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


# ----------------------------------------------------------------------
# Telemetry Frame Data Structure
# ----------------------------------------------------------------------

@dataclass
class DUMLFrame:
    length: int
    version: int
    sender_id: int
    receiver_id: int
    seq_num: int
    cmd_type: int
    cmd_set: int
    cmd_id: int
    payload: bytes


def parse_duml_frame(frame_bytes: bytes) -> Optional[DUMLFrame]:
    """Validates CRC16 and unpacks fields of a full DUML frame."""
    if len(frame_bytes) < 13:
        return None

    expected_crc16 = struct.unpack("<H", frame_bytes[-2:])[0]
    actual_crc16 = calc_crc16(frame_bytes[:-2])
    if expected_crc16 != actual_crc16:
        logger.debug(f"CRC16 mismatch: expected {expected_crc16:04x}, got {actual_crc16:04x}")
        return None

    length_ver = struct.unpack("<H", frame_bytes[1:3])[0]
    length = length_ver & 0x3FF
    version = (length_ver >> 10) & 0x3F

    sender_id = frame_bytes[4]
    receiver_id = frame_bytes[5]
    seq_num = struct.unpack("<H", frame_bytes[6:8])[0]
    cmd_type = frame_bytes[8]
    cmd_set = frame_bytes[9]
    cmd_id = frame_bytes[10]
    payload = frame_bytes[11:-2]

    return DUMLFrame(
        length=length,
        version=version,
        sender_id=sender_id,
        receiver_id=receiver_id,
        seq_num=seq_num,
        cmd_type=cmd_type,
        cmd_set=cmd_set,
        cmd_id=cmd_id,
        payload=payload,
    )


# ----------------------------------------------------------------------
# Asynchronous Stream Handler & Buffer Reassembly
# ----------------------------------------------------------------------

class DJITelemetryProtocol(asyncio.Protocol):
    def __init__(self, on_frame_callback):
        self.buffer = bytearray()
        self.on_frame_callback = on_frame_callback
        self.transport = None

    def connection_made(self, transport):
        self.transport = transport
        logger.info("Serial transport established.")

    def data_received(self, data: bytes):
        self.buffer.extend(data)
        self._process_buffer()

    def _process_buffer(self):
        while len(self.buffer) >= 4:
            # 1. Search for frame magic byte
            if self.buffer[0] != MAGIC_BYTE:
                try:
                    next_magic = self.buffer.index(MAGIC_BYTE)
                    del self.buffer[:next_magic]
                except ValueError:
                    self.buffer.clear()
                    break

            if len(self.buffer) < 4:
                break

            # 2. Extract length and validate CRC8 on header
            length_ver = struct.unpack("<H", self.buffer[1:3])[0]
            frame_len = length_ver & 0x3FF
            header_crc = self.buffer[3]

            if frame_len < 13 or frame_len > 1024:
                del self.buffer[0]
                continue

            if calc_crc8(self.buffer[:3]) != header_crc:
                logger.debug("CRC8 header validation failed; sliding 1 byte.")
                del self.buffer[0]
                continue

            # 3. Wait for the complete frame to accumulate
            if len(self.buffer) < frame_len:
                break

            # 4. Extract frame slice and parse
            raw_frame = bytes(self.buffer[:frame_len])
            del self.buffer[:frame_len]

            frame = parse_duml_frame(raw_frame)
            if frame:
                self.on_frame_callback(frame)

    def connection_lost(self, exc):
        logger.warning(f"Connection lost: {exc}")


# ----------------------------------------------------------------------
# Telemetry Dispatcher & Main Entry Point
# ----------------------------------------------------------------------

def handle_duml_frame(frame: DUMLFrame):
    """Routes validated DUML frames to specific subsystem handlers."""
    if frame.cmd_set == 0x03:
        logger.info(
            f"[FC PUSH] CmdID: 0x{frame.cmd_id:02X} | Seq: {frame.seq_num:05d} | "
            f"Payload ({len(frame.payload)}B): {frame.payload[:8].hex()}..."
        )
    else:
        logger.debug(
            f"[OTHER] Set: 0x{frame.cmd_set:02X} | CmdID: 0x{frame.cmd_id:02X} | "
            f"Len: {frame.length}"
        )


async def main(port: str, baudrate: int = 115200):
    logger.info(f"Opening direct USB telemetry link on {port} ({baudrate} baud)...")
    loop = asyncio.get_running_loop()

    while True:
        try:
            transport, protocol = await serial_asyncio.create_serial_connection(
                loop,
                lambda: DJITelemetryProtocol(on_frame_callback=handle_duml_frame),
                port,
                baudrate=baudrate
            )
            while not transport.is_closing():
                await asyncio.sleep(1)
        except (OSError, serial_asyncio.serial.SerialException) as err:
            logger.error(f"Port {port} error: {err}. Retrying in 3 seconds...")
            await asyncio.sleep(3)


if __name__ == "__main__":
    import sys
    serial_port = sys.argv[1] if len(sys.argv) > 1 else "/dev/ttyACM0"
    try:
        asyncio.run(main(serial_port))
    except KeyboardInterrupt:
        logger.info("Listener stopped by user.")
