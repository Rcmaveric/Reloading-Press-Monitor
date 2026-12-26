> **⚠️ SAFETY WARNING & DISCLAIMER**
>
> Ammunition reloading is an **inherently dangerous process**. Improper charges (double charges, squibs, wrong powder), damaged components, or mechanical failures can cause catastrophic firearm damage, severe injury, or death.
>
> - **Operator assistance only:** Every script, sensor, alarm, and future automation feature in this repository is meant to **assist** an attentive human operator — **never** to replace active, eyes-on supervision. Do not leave a press unattended while operating, even with sensors or alarms enabled.
> - **Never rely solely on DIY electronics:** Sensors, microcontrollers, software, and wireless links can fail, drift, or miss a fault. Always verify powder charges, primer seating, case condition, and published load data directly using established safe reloading practices.
> - **No warranty / use at your own risk:** This project is provided **"AS IS"**, without warranty of any kind, express or implied. By building, modifying, or using any hardware or code from this repository, you accept full responsibility for safe operation and any resulting damage or injury.

# What is it:
  This is a WEB GUI hosted on a Raspberry PI or similar SBC or any repurposed hardware. The SBC interfaces with cameras to monitor your primer pockets and powder levels of your cases. If we have come that far, why not add some more functionality. I am designing independent modules and GUI that will work by themselves or together. 

# Why do we need it:
  I own about every flavor of Lee Reloading press. More importantly I use a Lee Progressive Press. They can be finnicky in operation. This is to improve the safety and reliability of those presses and add some quality of life to the process. I wouldn't automate a Lee Reloading Press, but you can get pretty close. Maybe we will add that functionality one day. 

# Why do this:
  This nothing new. There are press automating kits you can get (usually designed for Dillion Precision Presses). There are is all ready some proprietary systems availability. They are expensive and you get what you get when it comes to functionality. My aim was to replicate their functionality and expand it into a modular and universal environment. I want a Graphical interface that can be used if needed or wanted. I wanted little modules to improve primer feeding and monitoring and the same for powder. They will work offline independently or can be linked to a host graphical user interface. Then you can just link what ever tablet, phone, laptop, or monitor to the host. If you don't know, you can USB tether a tablet pr phone to an RPI and SSH into the RPI... Since this is a Web app, you just need to go to the web address, or you can link the Host to your homes wifi and go cordless.

## Current Progress:
  Main program:
    Working: Dual cameras, Counter, dual-feeder Motor Controller (speeds, Auto, manual Feed, persistent flash settings), Powder Level gauge & Low Powder alarm (with out-of-range Blue fault state), Form Logging, CSV editor, and 3-state Low Cases / Low Bullets warnings (Yellow auto-clears, Red shuts down Auto & latches until reset).
    Not Working Yet: Primer and Powder vibrators haven't been migrated; Powder Level GUI Silence/threshold settings and OLED/ToF upgrade are planned.

  Hardware Modules:
    Counter: Counts and reports button presses over USB serial. The GUI and Pico share a reset signal. Currently drives a 20x4 I2C LCD.
    
    Motor Controller: Dual-channel DC motor controller using PWM signals to adjust Case & Bullet feeder speeds. Includes manual Feed and Auto mode, 2-stage watchdog alarms (Yellow warning + Red caution/shutdown with latch reset), visual LEDs, and an optional active buzzer. Yellow warnings auto-clear once refilled; Red cautions stop Auto mode and stay latched until corrected and reset.

    Powder Level Sensor: Uses an HC-SR04 ultrasonic sensor (via logic level shifter), HW-478 RGB LED (Green / Yellow / Red + Blue out-of-range fault), active buzzer with mute switch, KY-004 reset button, persistent `powder_settings.json`, and USB serial sync to the GUI's Powder Level gauge & Low Powder button. Yellow auto-clears (2 beeps on entry); Red latches steady alarm after a delay until reset.


# File Architecture:
Main.py : this is the program. Run it and have fun. Requires NiceGUI and CV2 to be installed. You will also need the required folders in the same folder as main.py

## Assets: 
Required folder. contains optional logos. Pick your own or use one of the included. Also have the picture place holders for the cams when they are disabled

## Data:
Required folder. It contains the settings json and csv files. You can actually customize them and the program will adapt. Maybe you want more or less information. I built them based on what i want logged. A note about functionality: You have to enable HTTPS to copy out of the website to your host clipboard. A security implementation on some devices. I use the Reloading_Log.csv more as temp file. I will copy what was reloaded out of there into my main reloading log and clear it out sometimes.

A note about the CSV's. Your column names are case sensitive. If you miss match the capitalization the form wont prefill.

## Micro_Controller_Files:
These are the files needed for your micro controllers. Drop the associated files (sans `description.md`, which explains what that folder's `main.py` does) onto a MicroPython-enabled micro controller and wire it up following `Wiring.md`. One thing I learned: when you wire things up, check with a meter first and then run a REPL test. 

## Archived_GUIs

This folder serves as a historical record of where I started and how the app evolved. My GUI started with GUIZero, moved to Tkinter, and now uses NiceGUI.


## Working_Sensors_RPI
Historical reference. These are the original standalone sensor scripts wired directly to a Raspberry Pi (before migrating modules onto Pico boards).


## Ideas

- `GUI.png`: mockup of the planned GUI.
- `Idea_Flow_Chart.jpg`: shows how all the pieces fit together.
- `RPI_circuit.cddx`: circuit diagram file showing the wiring layout.
- `RPI_circuit.png`: rendered image of the schematic above.


## Usefull Links

- Link to Thingivers for Lee Low Primer warning sensor houseing.KPK3iF gets full credit for creating it. I tested it and it works great. You just drill a small throught the primer feeder trough:  https://www.thingiverse.com/thing:4303576  
- In case you wonder how i watch the primers with a bore came: https://www.thingiverse.com/thing:3980090, full credit to RHaggmark for creating it.  
- If you are wondering how the case feeder connects to my reloading press: https://www.tinkercad.com/things/eshs1PygjrH. 
- Link to the TinkerCad Open Source Monitor if you wish to change it : https://www.tinkercad.com/things/efoQFT3AIY3
- Link to the TinkerCad Open Source Monitor if you wish to change it: https://www.tinkercad.com/things/7L2IhnNIFGC 
- Case Feeder I use: https://www.thingiverse.com/thing:3607034 use the remixed case dropper.  
- Bullet Feeder: Sorry everyone Thingiverse took down the OBF again created by AmmoMike.
- Powder Hopper Level Gauge & Alarm inspiration: full credit to **Nathan Darnell** — https://github.com/nathandarnell/Reloading-Powder-Hopper-Level-Gauge-and-Alarm (our MicroPython Pico version was written from scratch, inspired by his hopper level gauge & alarm concept).
  
God Bless you all that are good at 3D design. I suck at it but my parts are useable.
