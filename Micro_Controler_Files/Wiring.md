# Hardware Wiring: Counter

## Pinout Connections
| Board Pin | GPIO / Function | Wire Color | Destination Component | Component Pin | Notes / Voltage |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Pin 39 | VSYS | Red | 1N5819 Diode | Cathode | 4.5V after diode drop |
| Pin 38 | GND | Black | Common Ground Rail | GND | Shared with 5V PSU |
| Pin 6 | GP4 (I2C0 SDA) | Blue | 16x2 I2C LCD | SDA | 3.3V logic |
| Pin 7 | GP5 (I2C0 SCL) | Yellow | 16x2 I2C LCD | SCL | 3.3V logic |
| Pin 19 | GP14 / SW1 | White | Switch | Top Row | Passes Ground |
| Pin 22 | GP17 / SW2 | White | Switch | Top Row | Passes Ground |

#### 3. Inline Pin Header Block in Python

```python
"""
HARDWARE PINOUT (Pico 2 W)
--------------------------
# --- Pin Config (Raspberry Pi Pico GP numbers) ---
COUNT_PIN = 14
RESET_PIN = 17
# GP4 (SDA) and GP5 (SCL) belong to hardware bus I2C(0) on the Pico.
# If you move these on another project, match the Pico pinout for I2C(0) or I2C(1).
I2C_SDA_PIN = 4
I2C_SCL_PIN = 5
LCD_ADDR = 0x27  # Change to 0x3F if i2c.scan() returned 0x3f
"""

from machine import Pin, I2C

i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=400000)
feeder_relay = Pin(15, Pin.OUT)
```

```mermaid
flowchart LR
    PSU["5V DC Supply"] -->|"+5V"| D1["1N5819 Diode"]
    D1 -->|"4.5V"| Pico["Pico (Pin 39 VSYS)"]
    PSU -->|"+5V"| LCD["I2C LCD (VCC)"]
    Pico -->|"GP4 / GP5 (I2C)"| LCD
    PSU --- GND(("Common GND")) --- Pico & LCD
    GND --> SW1["SW1"] --> GP14["GP14 (Pin 19)"]
    GND --> SW2["SW2"] --> GP17["GP17 (Pin 22)"]
```