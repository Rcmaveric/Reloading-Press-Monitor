# Working Sensors (Raspberry Pi Direct GPIO)

Reference collection of the original standalone scripts wired directly to a **Raspberry Pi's GPIO** before migrating modules onto **Raspberry Pi Pico** boards running MicroPython.

- **`Open_Press_Counterr.py`:** Working press & primer counter (primer countdown idea inspired by **Jmorris** on Cast Bullets). `S1` counts rounds up from `0` and primers down from `100` while pulsing the primer and powder vibrator motors; `S2` resets the round counter; `S3` resets the primer counter back to `100`.
- **`Low_Primer_Warning.py`:** Timed LDR primer alert — light sensed for `3 s` raises the alert (filtering out normal brief feeds); extended light (`> 8 s`) triggers low case/bullet warnings. Standalone script (not wired into the NiceGUI app).
- **`Bullet_and_Case_Feed.py`:** Drives both the case feeder and bullet feeder together using two relays.
- **`Case_Feeder_Control.py` / `Bullet_Feeder_Control.py`:** Single-relay versions kept separate because the two feeders are wired differently.
