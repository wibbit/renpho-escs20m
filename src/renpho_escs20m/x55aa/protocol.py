"""Wire protocol for the Renpho 0x55aa framed variant (MorphoScan / R-MSC02).

Pure frame parsing / command building — no BLE I/O. Framing::

    55 AA | type | 00 | len | body(len) | checksum

``checksum`` is the 8-bit additive sum of every byte from ``0x55`` up to
(excluding) the checksum byte. Reverse-engineered from HCI snoop captures; see
``docs/scale-ble-findings.md`` in the Scales project.
"""

from __future__ import annotations

from typing import NamedTuple

from ..const import (
    BMI_KEY,
    BODY_FAT_KEY,
    IMPEDANCE_KEYS,
    SKELETAL_MUSCLE_PCT_KEY,
    VISCERAL_FAT_KEY,
    WEIGHT_KEY,
)

MAGIC = b"\x55\xaa"

# Frame types (byte 2).
TYPE_WEIGHT = 0x24          # lightweight weight-only frame
TYPE_FINAL = 0x25           # final record (weight + impedance + composition)
TYPE_INTERMEDIATE = 0x26    # intermediate record (weight slot differs; unused here)

# Command types (host -> scale).
CMD_ACK = 0xB6              # per-frame acknowledgement

# Fragment tags (see FragmentReassembler).
FRAG_FIRST = 0xAD
FRAG_MIDDLE = 0xAE
FRAG_LAST = 0xAF

_HEADER_LEN = 5             # magic(2) + type(1) + 0x00(1) + len(1)

# Final-record (0x25) body layout (offsets are into the body, i.e. frame minus the
# 5-byte header). Verified against the manufacturer app's per-limb report.
#   body[2:6]   weight        BE32 / 100  (kg)
#   body[6]     impedance count (= 10)
#   body[7:27]  10 x BE16 / 10 (ohm) per-segment impedance (see IMPEDANCE_KEYS order)
#   body[28:30] body-fat %    BE16 / 10
#   body[30:32] BMI           BE16 / 10
#   body[32:34] skeletal-muscle % BE16 / 10
#   body[34:36] visceral fat  BE16
_WEIGHT_OFFSET = 2
_IMPEDANCE_OFFSET = 7
_COMPOSITION_OFFSET = 28


class Frame(NamedTuple):
    type: int
    body: bytes


def checksum(data: bytes) -> int:
    """8-bit additive sum of ``data``."""
    return sum(data) & 0xFF


def parse_frame(frame: bytes) -> Frame | None:
    """Validate and split a ``55 AA`` frame.

    Returns ``None`` on any mismatch (wrong magic, truncation, declared-length
    mismatch, or bad checksum).
    """
    if len(frame) < _HEADER_LEN + 1:
        return None
    if frame[0:2] != MAGIC:
        return None
    body_len = frame[4]
    if len(frame) != _HEADER_LEN + body_len + 1:
        return None
    if checksum(frame[:-1]) != frame[-1]:
        return None
    return Frame(frame[2], bytes(frame[_HEADER_LEN:_HEADER_LEN + body_len]))


def build_frame(frame_type: int, body: bytes) -> bytes:
    """Assemble ``55 AA type 00 len body checksum``."""
    head = bytes([MAGIC[0], MAGIC[1], frame_type, 0x00, len(body)]) + bytes(body)
    return head + bytes([checksum(head)])


def build_ack(seq: int) -> bytes:
    """Per-frame ack: body is ``<seq> 01``. Matches the captured ``55aab6...``."""
    return build_frame(CMD_ACK, bytes([seq & 0xFF, 0x01]))


class FragmentReassembler:
    """Rebuilds a ``55 AA`` frame split across three indications.

    Each fragment payload is ``tag seq index <data...>`` (3-byte header); the
    inner frame is the concatenation of the three fragments' data, in
    ``FRAG_FIRST -> FRAG_MIDDLE -> FRAG_LAST`` order. :meth:`feed` returns the
    inner frame bytes when ``FRAG_LAST`` closes a trio started by
    ``FRAG_FIRST``, otherwise ``None``. Any out-of-order fragment resets the
    buffer.
    """

    def __init__(self) -> None:
        self._parts: list[bytes] = []
        self._started = False

    def feed(self, payload: bytes) -> bytes | None:
        if len(payload) < 3:
            return None
        tag = payload[0]
        data = bytes(payload[3:])
        if tag == FRAG_FIRST:
            self._parts = [data]
            self._started = True
            return None
        if tag == FRAG_MIDDLE:
            if self._started:
                self._parts.append(data)
            return None
        if tag == FRAG_LAST:
            if not self._started:
                return None
            self._parts.append(data)
            joined = b"".join(self._parts)
            self._parts = []
            self._started = False
            start = joined.find(MAGIC)
            return joined[start:] if start >= 0 else None
        return None


def _u16_be(b: bytes, i: int) -> int:
    return (b[i] << 8) | b[i + 1]


def _u32_be(b: bytes, i: int) -> int:
    return (b[i] << 24) | (b[i + 1] << 16) | (b[i + 2] << 8) | b[i + 3]


def _parse_final_record(body: bytes) -> dict[str, float | int] | None:
    """Decode a final-record (0x25) body into a measurements dict.

    All multi-byte values are big-endian. See the offset map above.
    """
    if len(body) < _COMPOSITION_OFFSET + 8:
        return None
    result: dict[str, float | int] = {WEIGHT_KEY: _u32_be(body, _WEIGHT_OFFSET) / 100}
    for i, key in enumerate(IMPEDANCE_KEYS):
        result[key] = _u16_be(body, _IMPEDANCE_OFFSET + 2 * i) / 10
    result[BODY_FAT_KEY] = _u16_be(body, _COMPOSITION_OFFSET) / 10
    result[BMI_KEY] = _u16_be(body, _COMPOSITION_OFFSET + 2) / 10
    result[SKELETAL_MUSCLE_PCT_KEY] = _u16_be(body, _COMPOSITION_OFFSET + 4) / 10
    result[VISCERAL_FAT_KEY] = _u16_be(body, _COMPOSITION_OFFSET + 6)
    return result


def parse_measurement(frame: bytes) -> dict[str, float | int] | None:
    """Parse a whole ``55 AA`` frame into a measurements dict.

    Handles the final record (``0x25``) and the lightweight weight-only frame
    (``0x24``). Returns ``None`` for any other frame type or an invalid frame.
    """
    parsed = parse_frame(frame)
    if parsed is None:
        return None
    if parsed.type == TYPE_FINAL:
        return _parse_final_record(parsed.body)
    if parsed.type == TYPE_WEIGHT and len(parsed.body) >= _WEIGHT_OFFSET + 4:
        return {WEIGHT_KEY: _u32_be(parsed.body, _WEIGHT_OFFSET) / 100}
    return None
