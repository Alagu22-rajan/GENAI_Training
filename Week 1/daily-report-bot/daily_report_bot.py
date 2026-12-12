import time
import pyautogui as gui
import pyperclip
import os
from datetime import datetime

gui.FAILSAFE = True

# 1. Open Chrome
gui.hotkey("win", "r")
time.sleep(2)

gui.write("chrome --guest --new-window https://finance.yahoo.com/quote/%5ENSEI/")
gui.press("enter")
time.sleep(5)

# 2. Maximize Chrome and click webpage
gui.hotkey("win", "up")
time.sleep(3)

width, height = gui.size()
gui.click(width * 3 // 4, height * 3 // 4)
time.sleep(5)

# 3. Copy webpage content
gui.hotkey("ctrl", "a")
time.sleep(3)

gui.hotkey("ctrl", "c")
time.sleep(5)

# Store copied content
data = pyperclip.paste()

# Split content into separate lines
lines = data.splitlines()

# 4. Open Excel
gui.hotkey("win", "r")
time.sleep(3)

gui.write("excel", interval=0.2)
gui.press("enter")
time.sleep(10)

# 5. Create a blank workbook
gui.hotkey("ctrl", "n")
time.sleep(3)

gui.hotkey("win", "up")
time.sleep(3)

# 6. Generate current date and time
now = datetime.now()
today = now.strftime("%Y-%m-%d")
current_time = now.strftime("%Y-%m-%d %H:%M:%S")

# 7. Prepare Excel headers
report = "Date & Time\tWebpage Content\tComment\n"

# Add each webpage line into a separate row
for line in lines:
    if line.strip():
        report += f"{current_time}\t{line}\tWebsite accessible\n"

# 8. Paste formatted data into Excel
gui.hotkey("ctrl", "home")
pyperclip.copy(report)

gui.hotkey("ctrl", "v")
time.sleep(5)

# 9. Adjust Excel column width
gui.hotkey("ctrl", "a")
gui.press(["alt", "h", "o", "i"], interval=0.5)
gui.hotkey("ctrl", "home")

# 10. Save Excel file
filename = os.path.abspath(f"daily_report_{today}.xlsx")

gui.press("f12")
time.sleep(8)

gui.hotkey("ctrl", "a")
pyperclip.copy(filename)
gui.hotkey("ctrl", "v")
gui.press("enter")
time.sleep(8)

# 12. Close Microsoft Excel
gui.hotkey("alt", "f4")
time.sleep(15)

# 11. Take screenshot
gui.screenshot(f"daily_report_{today}.png")

print("Daily Report Automation Completed")