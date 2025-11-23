"""
Complete test: Launch Comet and monitor window creation
"""
import subprocess
import time
import win32gui
import win32process
import winreg
from pathlib import Path

def get_comet_path():
    """Find Comet executable"""
    registry_paths = [
        (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\App Paths\comet.exe"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\comet.exe")
    ]
    
    for hkey, subkey in registry_paths:
        try:
            with winreg.OpenKey(hkey, subkey) as key:
                path, _ = winreg.QueryValueEx(key, "")
                if path and Path(path).exists():
                    return path
        except:
            continue
    
    fallback = r"C:\Users\Barry\AppData\Local\Perplexity\Comet\Application\comet.exe"
    if Path(fallback).exists():
        return fallback
    
    return None

def find_windows_by_title(keyword):
    """Find windows containing keyword in title"""
    windows = []
    
    def enum_callback(hwnd, _):
        if win32gui.IsWindowVisible(hwnd):
            title = win32gui.GetWindowText(hwnd)
            if keyword.lower() in title.lower():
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

def main():
    print("=" * 60)
    print("Comet Window Detection Test")
    print("=" * 60)
    print()
    
    # Find Comet
    comet_path = get_comet_path()
    if not comet_path:
        print("✗ Comet not found")
        return
    
    print(f"✓ Found Comet: {comet_path}")
    print()
    
    # Launch Comet
    print("Launching Comet...")
    DETACHED_PROCESS = 0x00000008
    proc = subprocess.Popen([comet_path], creationflags=DETACHED_PROCESS)
    pid = proc.pid
    print(f"✓ Launched with PID = {pid}")
    print()
    
    # Monitor for windows
    print("Monitoring for Comet windows (30 seconds)...")
    print("Checking every 2 seconds...")
    print()
    
    for i in range(15):  # 15 checks over 30 seconds
        elapsed = i * 2
        print(f"[{elapsed}s] Checking...")
        
        # Look for any window with Comet/Perplexity
        windows = find_windows_by_title("comet")
        if not windows:
            windows = find_windows_by_title("perplexity")
        
        if windows:
            print(f"  ✓ FOUND {len(windows)} window(s)!")
            for w in windows:
                print(f"    HWND: {w['hwnd']}")
                print(f"    Title: '{w['title']}'")
                print(f"    PID: {w['pid']} {'← MATCH!' if w['pid'] == pid else ''}")
                print(f"    Rect: {w['rect']}")
            print()
            
            if any(w['pid'] == pid for w in windows):
                print("=" * 60)
                print("✓ SUCCESS: Window matches our launched PID!")
                print("=" * 60)
                return
        else:
            print("  No Comet windows found yet...")
        
        if i < 14:
            time.sleep(2)
    
    print()
    print("=" * 60)
    print("Monitoring complete.")
    print("If no window appeared, Comet might:")
    print("  - Use a different window title")
    print("  - Create windows under a different PID")
    print("  - Not create visible windows immediately")
    print("=" * 60)

if __name__ == "__main__":
    main()
