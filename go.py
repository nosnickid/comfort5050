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

# ==== SETUP VIRTUAL KEYBOARD ====
device = uinput.Device(KEY_MAPPING)
device.name = "Comfort5050 Virtual Keyboard"
print(f"Virtual keyboard ready, reading {HIDRAW_DEVICE}...")

# ==== READ HIDRAW ====
if not os.path.exists(HIDRAW_DEVICE):
    raise FileNotFoundError(f"{HIDRAW_DEVICE} not found. Check your device path!")

with open(HIDRAW_DEVICE, "rb") as hid:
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
