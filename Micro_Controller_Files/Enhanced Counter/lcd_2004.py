# lcd_2004.py - Minimal PCF8574 I2C driver for 2004A (20x4) character LCD
#
# HOW IT WORKS (why all the bit shifting?):
# The I2C backpack chip (PCF8574) only has 8 output pins total, and 4 of them
# are already spent on control lines (BACKLIGHT, ENABLE, RW, RS). That leaves
# only 4 pins for data (D4-D7), so every 8-bit command/character is split into
# two 4-bit halves ("nibbles"): high 4 bits first, then low 4 bits.
import time

# Standard HD44780 LCD command codes (from the controller datasheet)
LCD_CLR = 0x01           # Clear display and return cursor home
LCD_HOME = 0x02          # Return cursor home (unused helper constant)
LCD_ENTRY_MODE = 0x04    # Cursor direction settings
LCD_DISPLAY_CTRL = 0x08  # Display on/off, cursor, blink
LCD_FUNCTION_SET = 0x20  # 4-bit/8-bit mode, line count, font
LCD_SET_DDRAM = 0x80     # Move cursor to a memory address

# PCF8574 control pin bitmasks (which bit of the 8-bit byte drives each pin)
BACKLIGHT = 0x08  # Bit 3: keeps LCD backlight turned ON
ENABLE = 0x04     # Bit 2: pulsed high->low to tell the LCD "read the pins now"
RS = 0x01         # Bit 0: 0 = command byte, 1 = character text byte

# QUIRK of 20x4 HD44780 LCDs: rows are NOT laid out sequentially in memory!
# Row 0 flows into Row 2 (0x00 + 20 = 0x14), and Row 1 flows into Row 3 (0x40 + 20 = 0x54).
ROW_OFFSETS = (0x00, 0x40, 0x14, 0x54)


class I2cLcd:
    """Reusable MicroPython driver for a PCF8574-backed 20x4 (or 16x2) LCD."""

    def __init__(self, i2c, addr=0x27, rows=4, cols=20):
        self.i2c = i2c
        self.addr = addr
        self.rows = rows
        self.cols = cols
        self.backlight = BACKLIGHT
        # Wait for the LCD controller to finish waking up after power-on.
        time.sleep_ms(20)

        # Official HD44780 power-on handshake: reliably forces the LCD into
        # 4-bit mode no matter what state it woke up in.
        for cmd in (0x03, 0x03, 0x03, 0x02):
            self._write_nibble(cmd << 4)
            time.sleep_ms(5)

        self._cmd(LCD_FUNCTION_SET | 0x08)  # 4-bit, 2+ lines, 5x8 dots
        self._cmd(LCD_DISPLAY_CTRL | 0x04)  # Display on, cursor off
        self._cmd(LCD_ENTRY_MODE | 0x02)    # Move cursor left to right
        self.clear()

    def _write_byte(self, data):
        # Always OR in `self.backlight`, because writing to the PCF8574 sets
        # ALL 8 pins at once — omitting it would shut off the backlight!
        self.i2c.writeto(self.addr, bytes([data | self.backlight]))

    def _pulse_enable(self, data):
        # Raise ENABLE briefly, then clear ONLY the ENABLE bit (`& ~ENABLE`)
        # while keeping the data, RS, and backlight bits unchanged.
        self._write_byte(data | ENABLE)
        time.sleep_us(50)
        self._write_byte(data & ~ENABLE)
        time.sleep_us(50)

    def _write_nibble(self, data):
        self._write_byte(data)
        self._pulse_enable(data)

    def _send(self, value, mode=0):
        # High nibble (`value & 0xF0`), then shift low nibble into the upper
        # 4 bits (`(value << 4) & 0xF0`). `mode` is 0 for command, RS (1) for text.
        self._write_nibble((value & 0xF0) | mode)
        self._write_nibble(((value << 4) & 0xF0) | mode)

    def _cmd(self, cmd):
        self._send(cmd, 0)

    def clear(self):
        self._cmd(LCD_CLR)
        # Clear takes ~1.5ms on the LCD chip — skipping this wait drops characters.
        time.sleep_ms(2)

    def move_to(self, col, row):
        self._cmd(LCD_SET_DDRAM | (col + ROW_OFFSETS[row]))

    def putstr(self, text):
        # ord(ch) converts each character (e.g. 'A') to its ASCII number (65).
        for ch in str(text):
            self._send(ord(ch), RS)

    def write_line(self, row, text):
        """Write text to a row, padded with spaces to overwrite old characters."""
        # Faster and flicker-free compared to clear(). `:<cols` pads with trailing
        # spaces to erase old text; `[:self.cols]` truncates so it won't wrap rows.
        self.move_to(0, row)
        self.putstr(f"{text:<{self.cols}}"[:self.cols])
