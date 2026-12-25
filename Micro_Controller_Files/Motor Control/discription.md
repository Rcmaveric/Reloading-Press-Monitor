# What is it:
This motor controller is designed for a dual-channel DC motor controller (Case Feeder and Bullet Feeder). It sends PWM signals to adjust motor speeds and supports both manual Feed and automatic mode. It includes a two-stage watchdog with visual LEDs, an optional active buzzer (with hardware mute switch), persistent speed storage (`feeder_settings.json`), and non-blocking USB serial sync with the NiceGUI dashboard.

## Controls:
Each feeder has its own momentary buttons for speed increase/decrease (`+5%`/`-5%`), manual Feed (works anytime, even during a shutdown latch), and Auto mode toggle. A shared latch reset button clears shutdown latches, and an optional toggle switch enables or mutes the buzzer.

## How does it do it:
It uses a photo resistor (LDR) voltage divider to detect light levels. When mounted in a housing opposite an LED (optionally on a dimmer), it forms a cheap, repeatable, reliable break beam.

If the break beam isn't broken, the motor runs to feed. Once broken, the motor stops. The watchdog monitors how long a feeder stays waiting to feed without the beam changing:
- **Yellow (Low warning):** Gives the operator a heads-up to refill the hopper with a slow buzzer chirp while Auto keeps running. **Auto-clears** once refilled.
- **Red (Empty caution / shutdown):** Sounds a faster buzzer pulse, stops Auto mode on that feeder, and **stays latched** until the operator refills/clears the fault and presses Reset Latch. Manual Feed still works to jog or clear jams.
