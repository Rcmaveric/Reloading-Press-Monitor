# Hardware Wiring Reference

> **Safety reminder:** Always verify wiring with a multimeter before powering up, feed LDR dividers and IR obstacle modules from **`3.3V` (Pin 36)**, and keep **`5V`** signals off Pico GPIOs (use a logic level shifter or voltage divider on `HC-SR04` `ECHO`).

---

## 1. Counter Pico

### Pinout Connections
| Board Pin | GPIO / Function | Wire Color | Destination Component | Component Pin | Notes / Voltage |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Pin 39 | `VSYS` | Red | `1N5819` Diode | Cathode | ~4.5V after diode drop |
| Pin 38 | `GND` | Black | Common Ground Rail | GND | Shared with 5V PSU |
| Pin 6 | `GP4` (I2C0 SDA) | Blue | 20×4 I2C LCD | SDA | 3.3V logic |
| Pin 7 | `GP5` (I2C0 SCL) | Yellow | 20×4 I2C LCD | SCL | 3.3V logic |
| Pin 19 | `GP14` / `SW1` | White | Count Switch | Top Row | Active-low (`PULL_UP`, to GND) |
| Pin 22 | `GP17` / `SW2` | White | Reset Switch | Top Row | Active-low (`PULL_UP`, to GND) |

### Inline Pin Header Block in Python
```python
"""
HARDWARE PINOUT (Pico 2 W)
--------------------------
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

---

## 2. Pico Test Breadboard (Motor Control & Enhanced Counter Prep)

### Pinout Connections
| Board Pin | GPIO / Function | Wire Color | Destination Component | Component Pin | Notes / Voltage |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Pin 4 | `GP2` / Vibration Motor | Grey | Vib Motor 1 | IN | External power / active-high |
| Pin 5 | `GP3` / Vibration Motor | Grey | Vib Motor 2 | IN | External power / active-high |
| Pin 6 | `GP4` (I2C0 SDA) | Orange | I2C LCD | SDA | 3.3V logic |
| Pin 7 | `GP5` (I2C0 SCL) | Yellow | I2C LCD | SCL | 3.3V logic |
| Pin 9 | `GP6` / Increase | Brown | White Switch | Top Row | Active-low |
| Pin 10 | `GP7` / Decrease | Orange | Blue Switch | Top Row | Active-low |
| Pin 11 | `GP8` / Increase | Yellow | Grey Switch | Top Row | Active-low |
| Pin 12 | `GP9` / Decrease | Orange | Black Switch | Top Row | Active-low |
| Pin 14 | `GP10` / Run (Feed 1) | Green | Green Switch | Top Row | Active-low |
| Pin 15 | `GP11` / Run (Feed 2) | Blue | Green Switch | Top Row | Active-low |
| Pin 16 | `GP12` / Latch Reset or Toggle | Purple | Toggle / Button | Left / Signal | Active-low (center pin to GND) |
| Pin 17 | `GP13` / On or Off (Mute) | Grey | Toggle Switch | Left | Active-low (center pin to GND; right unused) |
| Pin 19 | `GP14` / Counter or Auto 1 | Yellow | Switch | Top Row | Active-low |
| Pin 21 | `GP16` / IR Signal | Brown | `LM393` IR Obstacle | Signal (`DO`) | Powered from `3.3V` for GPIO safety |
| Pin 22 | `GP17` / Reset or Auto 2 | Yellow | Switch | Top Row | Active-low |
| Pin 24 | `GP18` / LED3 (Red) | Yellow | LED | Anode (+) | Simulation / status LED |
| Pin 25 | `GP19` / LED2 (Yellow) | Green | LED | Anode (+) | Simulation / status LED |
| Pin 26 | `GP20` / LED1 (Case Motor) | Blue | LED | Anode (+) | Simulation / status LED |
| Pin 27 | `GP21` / Buzzer Signal | Yellow | Active Buzzer Module | Signal | Active-high to turn on module |
| Pin 30 | `RUN` / Hard Reset | Grey | Yellow Switch | Top Row | Active-low (to GND) |
| Pin 31 | `GP26` / LDR3 | Purple | LDR3 | TP3 | Voltage divider (`3.3V` + `10 kΩ`) |
| Pin 32 | `GP27` / LDR2 (Bullet) | Grey | LDR2 | TP2 | Voltage divider (`3.3V` + `10 kΩ`) |
| Pin 34 | `GP28` / LDR1 (Case) | White | LDR1 | TP1 | Voltage divider (`3.3V` + `10 kΩ`) |

### Additional Motor Control Per-Channel Status LEDs
*(One discrete LED lit per active channel; `GP18`/`GP19` above are assigned to Case Red/Yellow, and `GP20` stays reserved for Case motor PWM!)*
| Board Pin | GPIO / Function | Channel | Color | Notes |
| :--- | :--- | :--- | :--- | :--- |
| Pin 20 | `GP15` | Case Feeder | Green | Series resistor (`220–330 Ω`) — active & clear |
| Pin 25 | `GP19` | Case Feeder | Yellow | Low caution (reassigned from shared) |
| Pin 24 | `GP18` | Case Feeder | Red | Empty latch (blink = unacked, solid = acked) |
| Pin 21 | `GP16` | Bullet Feeder | Green | Series resistor (`220–330 Ω`) — active & clear |
| Pin 1 | `GP0` | Bullet Feeder | Yellow | Low caution |
| Pin 2 | `GP1` | Bullet Feeder | Red | Empty latch (blink = unacked, solid = acked) |

---

## 3. Powder Level Sensor Pico (`HC-SR04` + `HW-478` RGB)

### Pinout Connections
| Board Pin | GPIO / Function | Wire Color | Destination Component | Component Pin | Notes / Voltage |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Pin 1 | `GP0` / Green Status | — | RG Led Module | Green Pin | 220 Ohm Current limiter |
| Pin 2 | `GP1` / Red Status | — | RG Led Module | Red Pin | 220 Ohm Current limiter |
| Pin 16 | `GP12` / Alarm Reset | — | `KY-004` Button | Signal (`S`) | Active-low (`PULL_UP`, `VCC` to `3.3V`) |
| Pin 17 | `GP13` / Mute Toggle | Grey | Toggle Switch | Left | Active-low (center pin to GND; right unused) |
| Pin 21 | `GP16` / Trigger | Blue | `HC-SR04` Sonar | `TRIG` | Through logic level shifter (`3.3V ↔ 5V`) |
| Pin 22 | `GP17` / Echo | Green | `HC-SR04` Sonar | `ECHO` | Through logic level shifter (`5V ↔ 3.3V`) |
| Pin 24 | `GP18` / Blue | — | `HW-478` RGB LED | Blue | With external `220–330 Ω` series resistor |
| Pin 25 | `GP19` / Red | — | `HW-478` RGB LED | Red | With external `220–330 Ω` series resistor |
| Pin 26 | `GP20` / Green | — | `HW-478` RGB LED | Green | With external `220–330 Ω` series resistor |
| Pin 32 | `GP27` / Buzzer Signal | Yellow | Active Buzzer Module | Signal | Active-high to turn on module |
