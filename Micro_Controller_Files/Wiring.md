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

# Hardware Wiring: Pico Test Bread Board

## Pin-out Connections
| Board Pin | GPIO / Function | Wire Color | Destination Component | Component Pin | Notes / Voltage |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Pin 4 | GP 2 / Vibration Motor | Grey | Vib Motor 1 | In | External powder / Active High|
| Pin 5 | GP 3 / Vibration Motor | Grey | Vib Motor 2 | In | External powder / Active High|
| Pin 6 | GP4 (I2C0 SDA) | Orang | 16x2 I2C LCD | SDA | 3.3V logic |
| Pin 7 | GP5 (I2C0 SCL) | Yellow | 16x2 I2C LCD | SCL | 3.3V logic |
| Pin 9 | GP 6 / Increase | Brown | White Switch | Top Row | Active-Low |
| Pin 10 | GP 7 / Decrease | Orange | Blue Switch | Top Row | Active-Low |
| Pin 11 | GP 8 / Increase | Yellow | Grey Switch | Top Row | Active-Low |
| Pin 12 | GP 9 / Decrease | Orange | Black Switch | Top Row | Active-Low |
| Pin 14 | GP 10 / Run | Green | Green Switch| Top Row | Active-Low|
| Pin 15 | GP 11 / Run | Blue | Green Switch | Top Row | Active-Low|
| Pin 16 | GP 12 / On or Off | Purple | Toggle Switch, Center pin to ground | Left | Active-Low, right pin not used|
| Pin 17 | GP 13 / On or Off | Grey | Toggle Switch, Center pin to ground | Left | Active-Low, right pin not used|
| Pin 19 | GP14 / Counter | Yellow | Switch | Top Row | Active-Low |
| Pin 22 | GP17 / Reset Counter | Yellow | Switch | Top Row | Active-Low |
| Pin 24 | GP18 / LED3 | Yellow | Yellow LED | Positive Leg | For Simulations|
| Pin 25 | GP19 / LED2 | Green | Red LED | Positive Leg | For simulations |
| Pin 26 | GP20 / LED1 | Blue | Blue LED | Positive Leg | For Simulations |
| Pin 27 | GP 21 / Buzzer Signal | Yellows | Active Buzzer Module | signal | Active HIgh to turn on module|
| Pin 30 | RUN / Board Hard Reset | Grey | Yellow Switch | Top Row | Active Low|
| Pin 31 | GP 26 / LDR3 | Purple | LDR3 | TP3 | Voltage divider TP| 
| Pin 32 | GP 27 / LDR2 | Grey | LDR2 | TP2 | Voltage divider TP|
| Pin 34 | GP 28 / LDR1 | White | LDR1 | TP1 | Voltage divider TP|
| Pin 21 | GP 16 / Signal | Brown | IR Obstruction | Signal | wired to 3.3VDC for GP safety |

## Hardware Wiring: Pico Sonar Distance
## Pin-out Connections
| Board Pin | GPIO / Function | Wire Color | Destination Component | Component Pin | Notes / Voltage |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Pin 21 | GP 16 / Trigger | Blue | HC-SR04 Sonar distance | Trig | Through a Logic voltage gate|
| Pin 22 | GP 17 / Echo | Green | HC-SR04 Sonar distance | Echo | Through a Logic voltage gate|
| Pin 24 | GP 18/ Blue | None | GRB Led | Blue input | 3.3V directly connected|
| Pin 25 | GP 19/ Red | None |  GRB Led | Red input | 3.3V directly connected|
| Pin 26 | GP 20/ Green | None |  GRB Led | Green input | 3.3V directly connected|
| Pin 32 | GP 27 / Buzzer Signal | Yellows | Active Buzzer Module | signal | Active HIgh to turn on module|
| Pin 17 | GP 13 / On or Off | Grey | Toggle Switch, Center pin to ground | Left | Active-Low, right pin not used|
