"""
Debug script to list all windows and their PIDs
"""
import subprocess
import time
import win32gui
import win32process

print("Launching cmd.exe...")
proc = subprocess.Popen(["cmd.exe"])
target_pid = proc.pid
print(f"Target PID: {target_pid}")
print("\nWaiting 2 seconds...")
time.sleep(2.0)

print(f"\n{'='*80}")
print("All visible windows:")
print(f"{'='*80}")

def enum_callback(hwnd, results):
    if win32gui.IsWindowVisible(hwnd):
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        title = win32gui.GetWindowText(hwnd)
        is_iconic = win32gui.IsIconic(hwnd)
        rect = win32gui.GetWindowRect(hwnd)
        width = rect[2] - rect[0]
        height = rect[3] - rect[1]
        
        # Show all cmd.exe related windows or windows with our PID
        if "cmd" in title.lower() or pid == target_pid or "command" in title.lower():
            marker = "*** TARGET PID ***" if pid == target_pid else ""
            print(f"\nHWND: {hwnd} {marker}")
            print(f"  PID: {pid}")
            print(f"  Title: '{title}'")
            print(f"  Minimized: {is_iconic}")
            print(f"  Size: {width}x{height}")
            print(f"  Rect: {rect}")

win32gui.EnumWindows(enum_callback, None)

print(f"\n{'='*80}")
print(f"Looking specifically for PID {target_pid}...")
print(f"{'='*80}")

found = False
def find_callback(hwnd, results):
    global found
    _, pid = win32process.GetWindowThreadProcessId(hwnd)
    if pid == target_pid:
        found = True
        title = win32gui.GetWindowText(hwnd)
        visible = win32gui.IsWindowVisible(hwnd)
        iconic = win32gui.IsIconic(hwnd)
        rect = win32gui.GetWindowRect(hwnd)
        
        print(f"\nFound window with PID {target_pid}:")
        print(f"  HWND: {hwnd}")
        print(f"  Title: '{title}'")
        print(f"  Visible: {visible}")
        print(f"  Minimized: {iconic}")
        print(f"  Rect: {rect}")

win32gui.EnumWindows(find_callback, None)

if not found:
    print(f"\nNo window found with PID {target_pid}")
    print("This suggests the cmd.exe window might be:")
    print("  - Running in Windows Terminal (different parent process)")
    print("  - A child window of another process")
    print("  - Hidden or owned by the system")
