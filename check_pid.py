"""
Check if specific PID has a window
"""
import sys
import win32gui
import win32process

def find_windows_for_pid(target_pid):
    """Find all windows for a specific PID"""
    windows = []
    
    def enum_callback(hwnd, _):
        try:
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            if pid == target_pid:
                title = win32gui.GetWindowText(hwnd)
                visible = win32gui.IsWindowVisible(hwnd)
                minimized = win32gui.IsIconic(hwnd)
                rect = win32gui.GetWindowRect(hwnd)
                windows.append({
                    'hwnd': hwnd,
                    'title': title,
                    'visible': visible,
                    'minimized': minimized,
                    'rect': rect,
                    'pid': pid
                })
        except:
            pass
        return True
    
    win32gui.EnumWindows(enum_callback, None)
    return windows

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python check_pid.py <PID>")
        sys.exit(1)
    
    pid = int(sys.argv[1])
    print(f"Searching for windows with PID = {pid}...")
    print()
    
    windows = find_windows_for_pid(pid)
    
    if not windows:
        print(f"✗ No windows found for PID {pid}")
    else:
        print(f"✓ Found {len(windows)} window(s) for PID {pid}:")
        print()
        for w in windows:
            print(f"HWND: {w['hwnd']}")
            print(f"Title: '{w['title']}'")
            print(f"Visible: {w['visible']}")
            print(f"Minimized: {w['minimized']}")
            print(f"Rect: {w['rect']}")
            left, top, right, bottom = w['rect']
            print(f"Size: {right - left}x{bottom - top}")
            print("-" * 60)
