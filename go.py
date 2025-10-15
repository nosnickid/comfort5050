import grp
import pwd

import uinput
import os
import logging

logging.basicConfig(level=logging.DEBUG)
log = logging.getLogger(__name__)

# ==== CONFIGURATION ====
HIDRAW_DEVICE = "/dev/hidraw2"
FAV1_DOWN_VALUE = bytes([0x00, 0x00, 0x00, 0x00, 0x05, 0x00, 0x00])
FAV_UP_VALUE = bytes([0x00, 0x00, 0x00, 0x00, 0x01, 0x00, 0x00])
KEY_MAPPING = (uinput.KEY_LEFTSHIFT, uinput.KEY_F10)      # the key you want it to generate

def drop_privileges(uid_name='nobody', gid_name='nogroup'):
    # https://stackoverflow.com/questions/2699907/dropping-root-permissions-in-python

    if os.getuid() != 0:
        return

    running_uid = pwd.getpwnam(uid_name).pw_uid
    running_gid = grp.getgrnam(gid_name).gr_gid

    os.setgroups([])
    os.setgid(running_gid)
    os.setuid(running_uid)
    old_umask = os.umask(0o77)


def main():

    if not os.path.exists(HIDRAW_DEVICE):
        raise FileNotFoundError(f"{HIDRAW_DEVICE} not found. Check your device path!")

    uinput_fd = uinput.fdopen()
    device = uinput.Device(KEY_MAPPING, fd=uinput_fd)
    device.name = "Comfort5050 Virtual Keyboard"
    print(f"Virtual keyboard ready, reading {HIDRAW_DEVICE}...")

    with open(HIDRAW_DEVICE, "rb") as hid:
        drop_privileges() # No need to be root beyond this line.
        try:
            while True:
                header: bytes = hid.read(1)
                log.debug(f"header {header[0]:02x}")
                if header[0] == 0x07:
                    fav_key = hid.read(7)
                    # Check if the favourite key is pressed
                    if fav_key == FAV1_DOWN_VALUE:
                        log.debug("fav1 pressed")
                        device.emit_combo(KEY_MAPPING, 1)  # key press
                    elif fav_key == FAV_UP_VALUE:
                        log.debug("fav something released")
                        device.emit_combo(KEY_MAPPING, 0)  # key release

                if header[0] == 0x21:
                    hid.read(2)

        except KeyboardInterrupt:
            print("Exiting.")

if __name__ == "__main__":
    main()