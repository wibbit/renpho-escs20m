"""Constants for the Renpho ES-CS20M scale."""

NOTIFY_CHARACTERISTIC_UUID = "0000fff1-0000-1000-8000-00805f9b34fb"
COMMAND_CHARACTERISTIC_UUID = "0000fff2-0000-1000-8000-00805f9b34fb"

# Standard BLE SIG characteristics on the scale's Device Information services.
BATTERY_LEVEL_CHARACTERISTIC_UUID = "00002a19-0000-1000-8000-00805f9b34fb"
FIRMWARE_REVISION_CHARACTERISTIC_UUID = "00002a26-0000-1000-8000-00805f9b34fb"

WEIGHT_KEY = "weight"
BODY_FAT_KEY = "body_fat"
RESISTANCE_1_KEY = "resistance_1"
RESISTANCE_2_KEY = "resistance_2"

# Additional measurement keys used by the 0x55aa (MorphoScan) protocol.
BMI_KEY = "bmi"
SKELETAL_MUSCLE_PCT_KEY = "skeletal_muscle_percentage"
VISCERAL_FAT_KEY = "visceral_fat"
# Ten per-segment impedances (ohms), in the fixed on-wire order:
# [Trunk, Left-Arm, Right-Arm, Left-Leg, Right-Leg] at 20 kHz then 100 kHz.
# Verified against the manufacturer app's per-limb report across sessions.
IMPEDANCE_KEYS = (
    "impedance_trunk_20khz",
    "impedance_left_arm_20khz",
    "impedance_right_arm_20khz",
    "impedance_left_leg_20khz",
    "impedance_right_leg_20khz",
    "impedance_trunk_100khz",
    "impedance_left_arm_100khz",
    "impedance_right_arm_100khz",
    "impedance_left_leg_100khz",
    "impedance_right_leg_100khz",
)

__all__ = [
    "NOTIFY_CHARACTERISTIC_UUID",
    "COMMAND_CHARACTERISTIC_UUID",
    "BATTERY_LEVEL_CHARACTERISTIC_UUID",
    "FIRMWARE_REVISION_CHARACTERISTIC_UUID",
    "WEIGHT_KEY",
    "BODY_FAT_KEY",
    "RESISTANCE_1_KEY",
    "RESISTANCE_2_KEY",
    "BMI_KEY",
    "SKELETAL_MUSCLE_PCT_KEY",
    "VISCERAL_FAT_KEY",
    "IMPEDANCE_KEYS",
]
