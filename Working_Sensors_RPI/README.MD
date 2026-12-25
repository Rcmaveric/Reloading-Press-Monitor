# Files:

These are are the old sensors I got working on the Raspberry Pi. I have since migrated these sensors to modules on Pico boards. Nive thing is the code is alot similar. So you dont have to learn a new language.

- Open_Press_Count.py. Code works as it should. ***UPDate: Thanks to Jmorris from Cast Bullets for the primer counter idea. Stolen and imnplemted. S1 counts rounds up from zero and primers down from 100 and pulses the primer and powder vibrator motors. S2 resets round counter and S3 resets Primer counter back to 100 (user defined so change if you want). Need to add another switch to pause counter.  
- low_primer_warning: Event timed trigger solved. Once light is sensed for 3 seconds the alarm is raised. This will prevent false alarms during primer feeding. Then if light is sensed for longer tha 8 seconds a low bullet and case allarm goes off. I had use a different method in the code. This does work as is but not in the GUI code.*  
- Bullet_and_Case_Feeder.py: This will operate the case feeder and bullet feeder at once with two relays.  
- There are single relay operations if one just wants to drive a single relay. Files named accordingly because my bullet and case feeders are wired differently.  