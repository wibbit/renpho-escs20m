"""Tests for the 0x55aa framed protocol (MorphoScan / R-MSC02).

Golden vectors are real frames captured from the scale via an HCI snoop log
(2026-07-06 session A, weight 101.00 kg). See the Scales project's
``docs/scale-ble-findings.md``.
"""

from __future__ import annotations

from renpho_escs20m.const import (
    BMI_KEY,
    BODY_FAT_KEY,
    IMPEDANCE_KEYS,
    SKELETAL_MUSCLE_PCT_KEY,
    VISCERAL_FAT_KEY,
    WEIGHT_KEY,
)
from renpho_escs20m.x55aa import protocol as p

# --- real captured frames ---------------------------------------------------

# Reassembled final record (type 0x25), weight 101.00 kg.
FINAL = bytes.fromhex(
    "55aa2500240611000027740a00de0ca50c460894089c00cc0b570adf07b807be01010d011b01a5000b9c"
)
# The three raw indicate fragments (3-byte header: tag, seq, index; data at [3:]).
FRAG_AD = bytes.fromhex("ad060255aa2500240611000027740a00de0ca50c")
FRAG_AE = bytes.fromhex("ae0601460894089c00cc0b570adf07b807be0101")
FRAG_AF = bytes.fromhex("af06000d011b01a5000b9c")
# Lightweight weight-only frame (type 0x24), weight 101.00 kg.
WEIGHT_FRAME = bytes.fromhex("55aa240006031100002774d8")
# Per-frame ack observed for seq 0x01.
ACK1 = bytes.fromhex("55aab600020101b9")


# --- Task 2: frame codec + checksum + ack -----------------------------------


def test_checksum_is_8bit_additive_sum():
    assert p.checksum(FINAL[:-1]) == FINAL[-1]


def test_parse_frame_accepts_valid_final():
    frame = p.parse_frame(FINAL)
    assert frame is not None
    assert frame.type == 0x25
    assert len(frame.body) == 0x24


def test_parse_frame_rejects_bad_checksum():
    corrupt = bytearray(FINAL)
    corrupt[-1] ^= 0xFF
    assert p.parse_frame(bytes(corrupt)) is None


def test_parse_frame_rejects_wrong_magic():
    assert p.parse_frame(b"\x00\x00" + FINAL[2:]) is None


def test_parse_frame_rejects_short_and_length_mismatch():
    assert p.parse_frame(b"\x55\xaa\x25") is None       # too short
    assert p.parse_frame(FINAL[:-1]) is None            # missing checksum byte


def test_build_frame_roundtrips_through_parse():
    built = p.build_frame(0x25, FINAL[5:-1])
    assert built == FINAL
    assert p.parse_frame(built).body == FINAL[5:-1]


def test_build_ack_matches_captured_frame():
    assert p.build_ack(0x01) == ACK1


# --- Task 3: fragment reassembler -------------------------------------------


def test_reassembler_rebuilds_final_frame():
    r = p.FragmentReassembler()
    assert r.feed(FRAG_AD) is None
    assert r.feed(FRAG_AE) is None
    assert r.feed(FRAG_AF) == FINAL


def test_reassembler_ignores_non_fragment_payloads():
    r = p.FragmentReassembler()
    assert r.feed(bytes.fromhex("55aa220002050129")) is None


def test_reassembler_resets_on_new_first_fragment():
    r = p.FragmentReassembler()
    r.feed(FRAG_AD)
    r.feed(FRAG_AD)               # a fresh AD mid-sequence restarts cleanly
    r.feed(FRAG_AE)
    assert r.feed(FRAG_AF) == FINAL


def test_reassembler_drops_middle_without_first():
    r = p.FragmentReassembler()
    assert r.feed(FRAG_AE) is None
    assert r.feed(FRAG_AF) is None


# --- Task 4: measurement parsing --------------------------------------------


def test_parse_final_record_full():
    m = p.parse_measurement(FINAL)
    assert m is not None
    assert m[WEIGHT_KEY] == 101.00
    assert m[BODY_FAT_KEY] == 26.9
    assert m[BMI_KEY] == 28.3
    assert m[SKELETAL_MUSCLE_PCT_KEY] == 42.1
    assert m[VISCERAL_FAT_KEY] == 11
    # Per-segment impedances (ohms), in wire order — verified against the report:
    #   [Trunk, L-arm, R-arm, L-leg, R-leg] @ 20 kHz then @ 100 kHz.
    impedances = [m[k] for k in IMPEDANCE_KEYS]
    assert impedances == [22.2, 323.7, 314.2, 219.6, 220.4, 20.4, 290.3, 278.3, 197.6, 198.2]
    assert m["impedance_left_arm_20khz"] == 323.7
    assert m["impedance_right_leg_100khz"] == 198.2


def test_parse_weight_only_frame():
    m = p.parse_measurement(WEIGHT_FRAME)
    assert m == {WEIGHT_KEY: 101.00}


def test_parse_measurement_ignores_other_frames():
    assert p.parse_measurement(bytes.fromhex("55aa220002050129")) is None


def test_new_measurement_keys_exist():
    assert BMI_KEY == "bmi"
    assert SKELETAL_MUSCLE_PCT_KEY == "skeletal_muscle_percentage"
    assert VISCERAL_FAT_KEY == "visceral_fat"
    assert len(IMPEDANCE_KEYS) == 10
    assert IMPEDANCE_KEYS[0] == "impedance_trunk_20khz"
    assert IMPEDANCE_KEYS[1] == "impedance_left_arm_20khz"
    assert IMPEDANCE_KEYS[9] == "impedance_right_leg_100khz"
