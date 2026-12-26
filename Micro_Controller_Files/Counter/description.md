# What is it:
This module is just a counter with a display LCD. It has a count button and reset button. Counters are local and seperate from the NiceGUI.

## Controls:
Counter works off a micro switch press at the moment. Reset button reset both the GUI and Pico counts. GUI also has a reset button that can reset both the GUI and Pico counter.

## How does it do it:
A micro switch mounted to the ram, handle, or other place to count cycles. This can cause the cycles and count to be off (depending on press but for a Lee Progressive press you count will be 4 higher). So a reset button allows the GUI Count and Pico counts to be synced and a way to reset once you actually start dropping rounds. You can swap to a break beam style to prevent this. 