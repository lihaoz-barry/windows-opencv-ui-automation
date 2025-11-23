"""
Debug script to list all windows with "Comet" in their title
"""
import win32gui
import win32process

def list_comet_windows():
    """List all windows containing 'Comet' in the title"""
    windows = []
    
    def enum_callback(hwnd, _):
        if win32gui.IsWindowVisible(hwnd):
            title = win32gui.GetWindowText(hwnd)
            if "comet" in title.lower() or "perplexity" in title.lower():
                _, pid = win32process.GetWindowThreadProcessId(hwnd)
                rect = win32gui.GetWindowRect(hwnd)
                windows.append({
                    'hwnd': hwnd,
                    'title': title,
                    'pid': pid,
                    'rect': rect
                })
        return True
    
    win32gui.EnumWindows(enum_callback, None)
    return windows

if __name__ == "__main__":
    print("Searching for Comet/Perplexity windows...")
    print("Please make sure Comet Browser is running!")
    print()
    
    windows = list_comet_windows()
    
    if not windows:
        print("✗ No Comet windows found.")
        print("  Is Comet Browser running?")
    else:
        print(f"✓ Found {len(windows)} Comet window(s):")
        print()
        for w in windows:
            print(f"HWND: {w['hwnd']}")
            print(f"Title: {w['title']}")
            print(f"PID: {w['pid']}")
            print(f"Rect: {w['rect']}")
            print("-" * 60)
