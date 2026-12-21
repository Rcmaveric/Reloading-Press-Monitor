# What is it:
  This is a WEB GUI hosted on a Raspberry PI or similar SBC or any repurposed hardware. The SBC interafaces with cameras to monitor your pockets and powder levels of your cases. If we have come that far, why not add some more functionality. I am designing independant modules and GUI that will work by themselves or together. 

# Why do we need it:
  I own about every flavor of Lee Reloading press. More importantly I use a Lee Progressive Press. They can be finnicky in operation. This is to improve the safety and reliability of those presses and add some quality of life to the process. I wouldn't automate a Lee Reloading Press, but you can get pretty close. Maybe we will add that functionality one day. 

# Why do this:
  This nothing new. There are press automating kits you can get (usually designed for Dilion Presses). There are is all ready some proprietary systems availability. They are expensive and you get what you get when it comes to functionality. My aim was to replicate their functionality and expand it into a modular and universal environment. I want a Graphical interface that can be used if needed or wanted. I wanted little modules to improve primer feeding and monitoring and the same for powder. They will work offline independantly or can be linked to a host graphical user interface. Then you can just link what ever tablet, phone, laptop, or monitor to the host. If you dont know, you can USB tether a Galaxy tab to a RPI and SSH into the RPI... Since this is a Web app, you just need to go to the web address, or you can link the Host to your homes wifi.

## Current Progress:
  Main program:
    Working: Cameras, Counter, Form Logging, CSV editor.
    None Working: Primer and Powder Vibrators hasn't been migrated. Powder level doesn't work. Warnings are displayed only. Bullet and Case feeders dont work.

  Hardware Modules:
    Counter: It currently counts and reports button presses. Gui and Modules have their own counter and share a resset signal. This module will have several versions depending on what functionality is needed. It currently has an LCD. 


# File Architecture:

## Archived_GUIS

This folder serves as a historical progress of where I came and how i went. My gui started with GUIZero. Then it went to Tkinter. Now I have swtiched to NiceGui.

This is where they sit and their runctionality. They will not be developed further:

- 1_Old_Guizero: These were made with guizero. They have no functionality. I couldnt figure out how to incorporate OPencv. So left this  as reference and to show learning progression.  
- 2_Old_Tkinter: This is where i converted guizero code into tkinter code. Wasnt hard and slightly intuitive. Starting to wonder if I should go back to this. Create the static widgets and call them in. Then have the functional widgets in one place.  
- 3_1_Class_TK_Gui: I converted the old tkinter into a class based writing style. I was hoping to add better readability. This is now the main program file.  
  - Functionality is as follows:  
    - The forms works. You can clear and save reloading log into csv. App has its own log which you can copy and paste out of. You may also use the file, copy selection to copy your data to clip board and the simply paste into your own excel or open office file.
    - The recipe editor works and updates the pet loads combo box. You can edit your pet loads file your self with your favorite excel equavalent program. You must save as CSV file format though. Onboard editor works 4.0 though.
    - Both camera buttons work. You must verify your cam buttons device numbers. Plug two usb cams in and see what they are. Then manually input those numbers. Current defaults are 0 and 1. Thats what mine are. 
    - I have not written user manual yet. The file and functionality is there for when I get everything done. This will be the last thing I do.  
    - Current GPIO functionality: Counters work and export correctly. Motors vibrate correctly. Low primer warning works now with timing function, so warning gets set if no primers seen for .2 seconds.  Binding works and works like limit switches and if cycle takes longer than preset amount alert is set (this is for automation). Low case and low bullets work. If feeding takes longer than preset time then alert is set to refill hoppers. Bullet and case feeding functionality works. **For the Alerts:** Clicking the button resets the alerts. So if a lock is written for automation (not yet written) then clicking button would restart the automation. The silence button just shuts off the buzzer you can clear the fault. Then click the button and resume.  

- 3_2_Relaoding_Log: This is where the form is logged. Removed count entry and count is now pulled from the count box. This file is needed for program to function.  
- 3_3_Cartridge_Recipe: This is just an example I created of the recipe data base the user can define and call in to prefill entry widgets. This is the file that gets edited when you remove and add pet loads. Also the file you can manually edit if you so choose. This file is also needed for functionality.  
 

## Sensors Folder RPI
These are all sensors as if they were wired into a Raspberry PI

Where all the working sensors are:

- Open_Press_Count.py. Code works as it should. ***UPDate: Thanks to Jmorris from Cast Bullets for the primer counter idea. Stolen and imnplemted. S1 counts rounds up from zero and primers down from 100 and pulses the primer and powder vibrator motors. S2 resets round counter and S3 resets Primer counter back to 100 (user defined so change if you want). Need to add another switch to pause counter.  
- low_primer_warning: Event timed trigger solved. Once light is sensed for 3 seconds the alarm is raised. This will prevent false alarms during primer feeding. Then if light is sensed for longer tha 8 seconds a low bullet and case allarm goes off. *I had use a different method in the code. This does work as is but not in the GUI code.*  
- Bullet_and_Case_Feeder.py: This will operate the case feeder and bullet feeder at once with two relays.  
- There are single relay operations if one just wants to drive a single relay. Files named accordingly because my bullet and case feeders are wired differently.  

## Idea Folder

- GUI picture is GUI i plan on making.  
- Idea_Flow_Chart: Shows how i want it all to work.  
- RPI_curcuit.cddx: A curcuit diagram file to show how i am currently wired up  
- RPI_circut: a picture of the above file. Its my wire schematic.  


## Usefull Links

- Link to Thingivers for Lee Low Primer warning sensor houseing.KPK3iF gets full credit for creating it. I tested it and it works great. You just drill a small throught the primer feeder trough:  https://www.thingiverse.com/thing:4303576  
- In case you wonder how i watch the primers with a bore came: https://www.thingiverse.com/thing:3980090, full credit to RHaggmark for creating it.  
- If you are wondering how the case feeder connects to my reloading press: https://www.tinkercad.com/things/eshs1PygjrH. 
- Link to the TinkerCad Open Source Monitor if you wish to change it : https://www.tinkercad.com/things/efoQFT3AIY3
- Link to the TinkerCad Open Source Monitor if you wish to change it: https://www.tinkercad.com/things/7L2IhnNIFGC 
- Case Feeder I use: https://www.thingiverse.com/thing:3607034 use the remixed case dropper.  
- Bullet Feeder: Sorry everyone Thingiverse took down the OBF again created by AmmoMike.
  
God Bless you all that are good at 3D design. I suck at it but my parts are useable.
