import grp
import pwd

import uinput
import os
import logging
from typing import Dict, List

import click
from config import load_config, CONFIG_PATH

logging.basicConfig(level=logging.DEBUG)
log = logging.getLogger(__name__)

HIDRAW_DEVICE = "/dev/hidraw2"
FAV_UP_VALUE = bytes([0x00, 0x00, 0x00, 0x00, 0x01, 0x00, 0x00])


def drop_privileges(uid_name='nobody', gid_name='nogroup'):
    # https://stackoverflow.com/questions/2699907/dropping-root-permissions-in-python

    if os.getuid() != 0:
        return

    running_uid = pwd.getpwnam(uid_name).pw_uid
    running_gid = grp.getgrnam(gid_name).gr_gid

    os.setgroups([])
    os.setgid(running_gid)
    os.setuid(running_uid)
    os.umask(0o77)


def _run_mapping():
    # Load configuration
    hid_keys, uinput_keys = load_config(CONFIG_PATH)

    if not os.path.exists(HIDRAW_DEVICE):
        raise FileNotFoundError(f"{HIDRAW_DEVICE} not found. Check your device path!")

    # Prepare uinput device with union of all keys used
    all_keys: List[int] = sorted({code for combo in uinput_keys.values() for code in combo})
    uinput_fd = uinput.fdopen()
    device = uinput.Device(tuple(all_keys), fd=uinput_fd)
    device.name = "Comfort5050 Virtual Keyboard"
    print(f"Virtual keyboard ready, reading {HIDRAW_DEVICE}...")

    hid_to_name: Dict[bytes, str] = {v: k for k, v in hid_keys.items()}
    active_name: str | None = None

    with open(HIDRAW_DEVICE, "rb") as hid:
        drop_privileges()  # No need to be root beyond this line.
        try:
            while True:
                header: bytes = hid.read(1)
                if not header:
                    break
                log.debug(f"header {header[0]:02x}")
                if header[0] == 0x07:
                    fav_key = hid.read(7)
                    if not fav_key:
                        continue
                    # Press?
                    name = hid_to_name.get(fav_key)
                    if name is not None:
                        log.debug(f"{name} pressed")
                        device.emit_combo(uinput_keys[name], 1)
                        active_name = name
                    elif fav_key == FAV_UP_VALUE:
                        if active_name is not None:
                            log.debug(f"{active_name} released")
                            device.emit_combo(uinput_keys[active_name], 0)
                            active_name = None
                        else:
                            log.debug("fav released but no active mapping")

                if header[0] == 0x21:
                    hid.read(2)

        except KeyboardInterrupt:
            print("Exiting.")


@click.group()
def cli():
    """Comfort5050 CLI"""
    pass


@cli.command(name="run")
def run_cmd():
    _run_mapping()


@cli.command()
def examine():
    """Read HID bytes one by one and print them out."""
    if not os.path.exists(HIDRAW_DEVICE):
        raise FileNotFoundError(f"{HIDRAW_DEVICE} not found. Check your device path!")

    print(f"Examining raw HID stream from {HIDRAW_DEVICE}. Press Ctrl+C to stop.")
    with open(HIDRAW_DEVICE, "rb") as hid:
        drop_privileges()
        try:
            while True:
                b = hid.read(1)
                if not b:
                    break
                print(f"{b[0]:02x}")
        except KeyboardInterrupt:
            print("Exiting.")


if __name__ == "__main__":
    cli()