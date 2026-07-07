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
# Ten raw per-measurement impedance channels. Only ch3/ch8 are known to
# coincide with a displayed per-limb cell (Left-Leg 20k/100k) across sessions;
# the rest are unidentified, so keys are deliberately neutral.
IMPEDANCE_CH_KEYS = tuple(f"impedance_ch{i}" for i in range(10))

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
    "IMPEDANCE_CH_KEYS",
]
