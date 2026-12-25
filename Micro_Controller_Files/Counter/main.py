"""MicroPython Pico firmware: dual-button press counter with 20x4 I2C LCD + USB serial."""

import sys
import select
import time
from machine import Pin, I2C
from lcd_2004 import I2cLcd

# --- Pin Config (Raspberry Pi Pico GP numbers) ---
COUNT_PIN = 14
RESET_PIN = 17
# GP4 (SDA) and GP5 (SCL) belong to hardware bus I2C(0) on the Pico.
# If you move these on another project, match the Pico pinout for I2C(0) or I2C(1).
I2C_SDA_PIN = 4
I2C_SCL_PIN = 5
LCD_ADDR = 0x27  # Change to 0x3F if i2c.scan() returned 0x3f

# --- Hardware Setup ---
# RP2350-E9 Bug: When a pin in PULL_DOWN is triggered by an active-high signal,
# it can latch at ~2.1-2.3VDC instead of returning to zero.
# Switch to PULL_UP and use an active-low signal (button to GND) to trip.
count_btn = Pin(COUNT_PIN, Pin.IN, Pin.PULL_UP)
reset_btn = Pin(RESET_PIN, Pin.IN, Pin.PULL_UP)

# freq=400000 = 400 kHz Fast-Mode I2C (if a long wire causes garbled text, try 100000).
i2c = I2C(0, sda=Pin(I2C_SDA_PIN), scl=Pin(I2C_SCL_PIN), freq=400000)
lcd = I2cLcd(i2c, addr=LCD_ADDR, rows=4, cols=20)

# Local counter on the Pico. NOTE: if the Pico reboots on its own while the Pi
# already has a non-zero count, the two will differ until Reset is pressed.
local_count = 0
last_count_state = count_btn.value()
last_reset_state = reset_btn.value()

# NON-BLOCKING USB READ SETUP:
# Calling sys.stdin.readline() directly would freeze the loop and miss button
# presses while waiting for the Pi. select.poll() lets us peek without blocking.
poll = select.poll()
poll.register(sys.stdin, select.POLLIN)


def update_lcd(count):
    """Redraw all four LCD lines (note: count is zero-padded to 4 digits)."""
    lcd.write_line(0, "Cartridge Counter")
    lcd.write_line(1, "-" * 20)
    lcd.write_line(2, f"Count: {count:04d}")
    lcd.write_line(3, "GP14:+1   GP17:Reset")


# Draw initial screen
update_lcd(local_count)

while True:
    # 1. Counter button (GP14, active low with pull-Up)
    # FALLING-EDGE CHECK: `last == 1 and current == 0` triggers ONCE per press
    # instead of rapidly counting over and over while the button is held down.
    current_count_state = count_btn.value()
    if last_count_state == 1 and current_count_state == 0:
        local_count += 1
        update_lcd(local_count)
        # In MicroPython, print() sends straight over USB serial to the Pi's
        # SerialCounterBridge.readline().
        print("PRESS")
        # Simple 50ms debounce pause so mechanical switch bounce doesn't double-count.
        time.sleep_ms(50)
    last_count_state = current_count_state

    # 2. Physical Reset button (GP17, active-low with pull-up)
    # FALLING-EDGE CHECK: `last == 1 and current == 0` triggers ONCE on press.
    current_reset_state = reset_btn.value()
    if last_reset_state == 1 and current_reset_state == 0:
        local_count = 0
        update_lcd(local_count)
        print("RESET")
        time.sleep_ms(50)
    last_reset_state = current_reset_state

    # 3. USB command from Host GUI
    # poll.poll(0) returns immediately (0ms timeout) if no data is waiting.
    if poll.poll(0):
        line = sys.stdin.readline().strip()
        if line == "RESET":
            local_count = 0
            update_lcd(local_count)
            # Confirmation message (the Pi ignores lines other than PRESS/RESET).
            print("RESET_OK")

    # Small pause keeps the CPU relaxed while still checking buttons ~100x/sec.
    time.sleep_ms(10)
