import sys
import select
import time
from machine import Pin, I2C
from lcd_2004 import I2cLcd

# --- Pin Config ---
COUNT_PIN = 14
RESET_PIN = 15
I2C_SDA_PIN = 4
I2C_SCL_PIN = 5
LCD_ADDR = 0x27  # Change to 0x3F if i2c.scan() returned 0x3f

# --- Hardware Setup ---
count_btn = Pin(COUNT_PIN, Pin.IN, Pin.PULL_DOWN)
reset_btn = Pin(RESET_PIN, Pin.IN, Pin.PULL_DOWN)

i2c = I2C(0, sda=Pin(I2C_SDA_PIN), scl=Pin(I2C_SCL_PIN), freq=400000)
lcd = I2cLcd(i2c, addr=LCD_ADDR, rows=4, cols=20)

local_count = 0
last_count_state = count_btn.value()
last_reset_state = reset_btn.value()

poll = select.poll()
poll.register(sys.stdin, select.POLLIN)


def update_lcd(count):
    lcd.write_line(0, "Gipsy Lab Counter")
    lcd.write_line(1, "-" * 20)
    lcd.write_line(2, f"Count: {count:04d}")
    lcd.write_line(3, "GP14:+1   GP15:Reset")


# Draw initial screen
update_lcd(local_count)

while True:
    # 1. Counter button (GP14, active pull-down)
    current_count_state = count_btn.value()
    if last_count_state == 0 and current_count_state == 1:
        local_count += 1
        update_lcd(local_count)
        print("PRESS")
        time.sleep_ms(50)
    last_count_state = current_count_state

    # 2. Physical Reset button (GP15, active pull-down)
    current_reset_state = reset_btn.value()
    if last_reset_state == 0 and current_reset_state == 1:
        local_count = 0
        update_lcd(local_count)
        print("RESET")
        time.sleep_ms(50)
    last_reset_state = current_reset_state

    # 3. USB command from Host GUI
    if poll.poll(0):
        line = sys.stdin.readline().strip()
        if line == "RESET":
            local_count = 0
            update_lcd(local_count)
            print("RESET_OK")

    time.sleep_ms(10)