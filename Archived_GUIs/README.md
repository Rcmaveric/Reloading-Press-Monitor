# Files:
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
 