import os
import logging
from typing import Dict, Tuple

import uinput
import tomllib

log = logging.getLogger(__name__)

# Defaults used when no TOML config is present
DEFAULT_HID_KEYS: Dict[str, bytes] = {}
DEFAULT_UINPUT_KEYS: Dict[str, Tuple[int, ...]] = {}

# Config path can be overridden by environment
CONFIG_PATH = os.environ.get(
    "COMFORT5050_CONFIG",
    os.path.join(os.path.dirname(__file__), "comfort5050.toml"),
)


def _parse_uinput_value(val) -> Tuple[int, ...]:
    """Convert a config value into a tuple of uinput key codes.
    Simplified format:
    - single string: "KEY_F10"
    - list/array of strings: ["KEY_LEFTSHIFT", "KEY_F10"]
    """

    def name_to_code(name: str) -> int:
        n = name.strip()
        if not hasattr(uinput, n):
            raise ValueError(f"Unknown uinput key name: {name}")
        return getattr(uinput, n)

    if isinstance(val, str):
        s = val.strip()
        return (name_to_code(s),)

    if isinstance(val, list):
        if not all(isinstance(x, (str,)) for x in val):
            raise TypeError("uinput_keys list must contain only string key names like 'KEY_F10'")
        return tuple(name_to_code(str(x)) for x in val)

    raise TypeError(f"Unsupported uinput_keys value type: {type(val)}")


def load_config(path: str):
    """Load configuration from TOML file if present.
    Expected sections:
    [hid_keys]
    NAME = [0x00, 0x00, ...]
    [uinput_keys]
    NAME = ["KEY_LEFTSHIFT", "KEY_F10"] or "KEY_F10"
    """
    hid_keys: Dict[str, bytes] = dict(DEFAULT_HID_KEYS)
    uinput_keys: Dict[str, Tuple[int, ...]] = dict(DEFAULT_UINPUT_KEYS)

    if not os.path.exists(path):
        log.info(f"Config file not found at {path}; using defaults")
        return hid_keys, uinput_keys

    try:
        with open(path, "rb") as f:
            data = tomllib.load(f)
    except Exception as e:
        log.error(f"Failed to read TOML config {path}: {e}", exc_info=True)
        return hid_keys, uinput_keys

    # hid_keys
    if isinstance(data.get("hid_keys"), dict):
        for name, arr in data["hid_keys"].items():
            if not isinstance(arr, list) or not all(isinstance(x, int) for x in arr):
                log.warning(f"hid_keys.{name} must be a list of integers; got {arr!r}. Skipping.")
                continue
            try:
                hid_keys[str(name)] = bytes(arr)
            except ValueError as ve:
                log.warning(f"Invalid bytes for hid_keys.{name}: {ve}. Skipping.")

    # uinput_keys
    if isinstance(data.get("uinput_keys"), dict):
        for name, val in data["uinput_keys"].items():
            try:
                uinput_keys[str(name)] = _parse_uinput_value(val)
            except Exception as e:
                log.warning(f"Invalid uinput_keys.{name}: {e}. Skipping.")

    return hid_keys, uinput_keys
