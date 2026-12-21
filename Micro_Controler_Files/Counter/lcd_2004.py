# lcd_2004.py - Minimal PCF8574 I2C driver for 2004A (20x4) LCD
import time

LCD_CLR = 0x01
LCD_HOME = 0x02
LCD_ENTRY_MODE = 0x04
LCD_DISPLAY_CTRL = 0x08
LCD_FUNCTION_SET = 0x20
LCD_SET_DDRAM = 0x80

BACKLIGHT = 0x08
ENABLE = 0x04
RS = 0x01

ROW_OFFSETS = (0x00, 0x40, 0x14, 0x54)


class I2cLcd:
    def __init__(self, i2c, addr=0x27, rows=4, cols=20):
        self.i2c = i2c
        self.addr = addr
        self.rows = rows
        self.cols = cols
        self.backlight = BACKLIGHT
        time.sleep_ms(20)

        # Initialize in 4-bit mode
        for cmd in (0x03, 0x03, 0x03, 0x02):
            self._write_nibble(cmd << 4)
            time.sleep_ms(5)

        self._cmd(LCD_FUNCTION_SET | 0x08)  # 4-bit, 2+ lines, 5x8 dots
        self._cmd(LCD_DISPLAY_CTRL | 0x04)  # Display on, cursor off
        self._cmd(LCD_ENTRY_MODE | 0x02)    # Left to right
        self.clear()

    def _write_byte(self, data):
        self.i2c.writeto(self.addr, bytes([data | self.backlight]))

    def _pulse_enable(self, data):
        self._write_byte(data | ENABLE)
        time.sleep_us(50)
        self._write_byte(data & ~ENABLE)
        time.sleep_us(50)

    def _write_nibble(self, data):
        self._write_byte(data)
        self._pulse_enable(data)

    def _send(self, value, mode=0):
        self._write_nibble((value & 0xF0) | mode)
        self._write_nibble(((value << 4) & 0xF0) | mode)

    def _cmd(self, cmd):
        self._send(cmd, 0)

    def clear(self):
        self._cmd(LCD_CLR)
        time.sleep_ms(2)

    def move_to(self, col, row):
        self._cmd(LCD_SET_DDRAM | (col + ROW_OFFSETS[row]))

    def putstr(self, text):
        for ch in str(text):
            self._send(ord(ch), RS)

    def write_line(self, row, text):
        """Write text to a row, padded with spaces to overwrite old characters."""
        self.move_to(0, row)
        self.putstr(f"{text:<{self.cols}}"[:self.cols])