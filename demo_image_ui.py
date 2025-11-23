"""
Windows Image-based UI Automation Demo
=======================================

This script demonstrates a workflow for image-based UI automation on Windows:
1. Launch cmd.exe and get its PID
2. Find the cmd.exe window using Win32 APIs (PID-based lookup)
3. Draw a red border overlay around the window
4. Perform placeholder template matching using OpenCV

Dependencies:
    pip install pyautogui opencv-python numpy pywin32

Note: tkinter is included with standard Python distributions on Windows.
"""

import subprocess
import time
from pathlib import Path
from typing import Optional, Tuple
import argparse
import winreg

import cv2
import numpy as np
import pyautogui
import tkinter as tk
import win32gui
import win32process
import win32con
import win32api
from mss import mss
from PIL import Image


# Enable DPI awareness for high-resolution screenshots on Windows
import sys
if sys.platform == "win32":
    try:
        import ctypes
        # Set DPI awareness to capture full resolution screenshots
        # PROCESS_PER_MONITOR_DPI_AWARE = 2
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        print("✓ DPI awareness enabled for high-resolution screenshots")
    except Exception as e:
        print(f"⚠ Could not enable DPI awareness: {e}")
        pass


# ============================================================================
# APPLICATION CONFIGURATION
# ============================================================================

class AppConfig:
    """Configuration for different applications to automate"""
    
    def __init__(
        self,
        app_name: str,
        app_command: Optional[str] = None,
        registry_subkey: Optional[str] = None,
        fallback_path: Optional[str] = None,
        logo_filename: str = "logo.png",
        match_threshold: float = 0.8,
        is_console_app: bool = True,
        check_child_processes: bool = False,
        window_title_keywords: Optional[list] = None
    ):
        """
        Args:
            app_name: Display name of the application
            app_command: Simple command if no path needed (e.g. "cmd.exe")
            registry_subkey: Registry path to find the application
            fallback_path: Hardcoded fallback path
            logo_filename: Template image filename to match
            match_threshold: Matching confidence threshold (0.0 to 1.0)
            is_console_app: True for console apps (cmd), False for GUI apps (Comet)
            check_child_processes: True for multi-process apps (Chrome/Chromium browsers)
            window_title_keywords: Keywords to find window by title (fallback for single-instance apps)
        """
        self.app_name = app_name
        self.app_command = app_command
        self.registry_subkey = registry_subkey
        self.fallback_path = fallback_path
        self.logo_filename = logo_filename
        self.match_threshold = match_threshold
        self.is_console_app = is_console_app
        self.check_child_processes = check_child_processes
        self.window_title_keywords = window_title_keywords


# Predefined configurations
CMD_CONFIG = AppConfig(
    app_name="Command Prompt",
    app_command="cmd.exe",
    logo_filename="logo.png",
    match_threshold=0.8,
    is_console_app=True
)

COMET_CONFIG = AppConfig(
    app_name="Comet Browser",
    registry_subkey=r"Software\Microsoft\Windows\CurrentVersion\App Paths\comet.exe",
    fallback_path=r"C:\Users\Barry\AppData\Local\Perplexity\Comet\Application\comet.exe",
    logo_filename="comet_Assistant_Unactive.png",
    match_threshold=0.3,  # Lower threshold for fuzzy matching
    is_console_app=False,
    check_child_processes=True,  # Chromium multi-process architecture
    window_title_keywords=["Comet", "Perplexity"]  # Fallback: search by title
)

# Config registry
CONFIGS = {
    "cmd": CMD_CONFIG,
    "comet": COMET_CONFIG
}



# ============================================================================
# APPLICATION DISCOVERY AND LAUNCH
# ============================================================================

def get_application_path(config: AppConfig) -> Optional[str]:
    """
    Find the application executable path.
    
    For simple commands (like cmd.exe), returns the command directly.
    For registry-based apps, searches registry and fallback paths.
    
    Args:
        config: AppConfig with search parameters
        
    Returns:
        Path to executable or command string, None if not found
    """
    # If it's a simple command, return it directly
    if config.app_command:
        print(f"→ Using system command: {config.app_command}")
        return config.app_command
    
    # Otherwise, search registry and fallback paths
    print(f"→ Searching for {config.app_name}...")
    
    if config.registry_subkey:
        registry_paths = [
            (winreg.HKEY_CURRENT_USER, config.registry_subkey),
            (winreg.HKEY_LOCAL_MACHINE, config.registry_subkey)
        ]
        
        # Try registry lookups
        for hkey, subkey in registry_paths:
            try:
                with winreg.OpenKey(hkey, subkey) as key:
                    path, _ = winreg.QueryValueEx(key, "")
                    if path and Path(path).exists():
                        print(f"  ✓ Found in registry: {path}")
                        return path
            except FileNotFoundError:
                continue
            except Exception as e:
                print(f"  ⚠ Registry error: {e}")
    
    # Try fallback path
    if config.fallback_path and Path(config.fallback_path).exists():
        print(f"  ✓ Found at fallback location: {config.fallback_path}")
        return config.fallback_path
    
    print(f"  ✗ {config.app_name} not found in registry or fallback location")
    return None


def launch_application(app_path: str, config: AppConfig) -> int:
    """
    Launch an application and return its PID.
    
    Args:
        app_path: Path to executable or command string
        config: AppConfig with launch parameters
        
    Returns:
        Process ID of launched application
        
    Raises:
        Exception if launch fails
    """
    try:
        print(f"→ Attempting to launch {config.app_name}...")
        
        if config.is_console_app:
            # Use CREATE_NEW_CONSOLE for console applications
            CREATE_NEW_CONSOLE = 0x00000010
            proc = subprocess.Popen(
                [app_path],
                creationflags=CREATE_NEW_CONSOLE
            )
        else:
            # Use DETACHED_PROCESS for GUI applications
            DETACHED_PROCESS = 0x00000008
            proc = subprocess.Popen(
                [app_path],
                creationflags=DETACHED_PROCESS
            )
        
        pid = proc.pid
        print(f"✓ Successfully launched {config.app_name}, PID = {pid}")
        print(f"  A new {config.app_name} window should now be visible")
        return pid
    except FileNotFoundError as e:
        print(f"✗ ERROR: {app_path} not found in system PATH")
        print(f"  Exception type: {type(e).__name__}")
        print(f"  Details: {e}")
        raise
    except PermissionError as e:
        print(f"✗ ERROR: Permission denied when launching {config.app_name}")
        print(f"  Exception type: {type(e).__name__}")
        print(f"  Details: {e}")
        raise
    except Exception as e:
        print(f"✗ ERROR: Unexpected error when launching {config.app_name}")
        print(f"  Exception type: {type(e).__name__}")
        print(f"  Details: {e}")
        import traceback
        print(f"  Stack trace:")
        traceback.print_exc()
        raise


def launch_cmd() -> int:
    """
    Launch a cmd.exe window using subprocess.Popen and return its PID.
    Raise an exception or exit if launching fails.
    """
    try:
        print("→ Attempting to launch cmd.exe with a new console window...")
        
        # Use CREATE_NEW_CONSOLE flag to force creation of a visible window
        # This is Windows-specific
        import sys
        if sys.platform == "win32":
            # CREATE_NEW_CONSOLE = 0x00000010
            CREATE_NEW_CONSOLE = 0x00000010
            proc = subprocess.Popen(
                ["cmd.exe"],
                creationflags=CREATE_NEW_CONSOLE
            )
        else:
            # Fallback for non-Windows (shouldn't happen in this demo)
            proc = subprocess.Popen(["cmd.exe"])
        
        pid = proc.pid
        print(f"✓ Successfully launched cmd.exe, PID = {pid}")
        print(f"  A new Command Prompt window should now be visible")
        return pid
    except FileNotFoundError as e:
        print(f"✗ ERROR: cmd.exe not found in system PATH")
        print(f"  Exception type: {type(e).__name__}")
        print(f"  Details: {e}")
        raise
    except PermissionError as e:
        print(f"✗ ERROR: Permission denied when launching cmd.exe")
        print(f"  Exception type: {type(e).__name__}")
        print(f"  Details: {e}")
        raise
    except Exception as e:
        print(f"✗ ERROR: Unexpected error when launching cmd.exe")
        print(f"  Exception type: {type(e).__name__}")
        print(f"  Details: {e}")
        import traceback
        print(f"  Stack trace:")
        traceback.print_exc()
        raise


def get_child_processes(parent_pid: int) -> list:
    """
    Get all child process IDs of a parent process.
    
    This is crucial for multi-process applications like Chrome/Chromium browsers
    where the main process spawns child processes that own the actual windows.
    
    Args:
        parent_pid: Parent process ID
        
    Returns:
        List of child process IDs (including the parent itself)
    """
    import ctypes
    from ctypes import wintypes
    
    # Windows API functions
    CreateToolhelp32Snapshot = ctypes.windll.kernel32.CreateToolhelp32Snapshot
    Process32First = ctypes.windll.kernel32.Process32First
    Process32Next = ctypes.windll.kernel32.Process32Next
    CloseHandle = ctypes.windll.kernel32.CloseHandle
    
    TH32CS_SNAPPROCESS = 0x00000002
    
    class PROCESSENTRY32(ctypes.Structure):
        _fields_ = [
            ('dwSize', wintypes.DWORD),
            ('cntUsage', wintypes.DWORD),
            ('th32ProcessID', wintypes.DWORD),
            ('th32DefaultHeapID', ctypes.POINTER(wintypes.ULONG)),
            ('th32ModuleID', wintypes.DWORD),
            ('cntThreads', wintypes.DWORD),
            ('th32ParentProcessID', wintypes.DWORD),
            ('pcPriClassBase', wintypes.LONG),
            ('dwFlags', wintypes.DWORD),
            ('szExeFile', ctypes.c_char * 260)
        ]
    
    # Create snapshot of all processes
    snapshot = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snapshot == -1:
        print(f"  ⚠ Failed to create process snapshot")
        return [parent_pid]
    
    try:
        process_list = [parent_pid]  # Include parent itself
        pe32 = PROCESSENTRY32()
        pe32.dwSize = ctypes.sizeof(PROCESSENTRY32)
        
        # Get first process
        if not Process32First(snapshot, ctypes.byref(pe32)):
            return process_list
        
        # Find all child processes
        while True:
            if pe32.th32ParentProcessID == parent_pid:
                child_pid = pe32.th32ProcessID
                process_list.append(child_pid)
                # Recursively find children of children
                grandchildren = get_child_processes(child_pid)
                for grandchild in grandchildren:
                    if grandchild not in process_list and grandchild != child_pid:
                        process_list.append(grandchild)
            
            # Get next process
            if not Process32Next(snapshot, ctypes.byref(pe32)):
                break
        
        return process_list
        
    finally:
        CloseHandle(snapshot)


def get_window_rect_from_pid(pid: int, check_children: bool = False) -> Optional[Tuple[int, int, int, int]]:
    """
    Use Win32 APIs (pywin32) to find a visible, non-minimized top-level window
    whose process ID matches `pid`.
    
    For multi-process applications (like Chrome/Chromium browsers), set check_children=True
    to also search child processes.
    
    Args:
        pid: Target process ID
        check_children: If True, also check child processes for windows
        
    Return (left, top, right, bottom) in screen coordinates, or None if not found.
    """
    # Get list of PIDs to check
    if check_children:
        print(f"  → Searching for windows in process tree (parent + children)...")
        pids_to_check = get_child_processes(pid)
        print(f"  → Found {len(pids_to_check)} processes in tree: {pids_to_check[:5]}{'...' if len(pids_to_check) > 5 else ''}")
    else:
        pids_to_check = [pid]
    
    found_rect = None
    windows_checked = 0
    candidate_windows = 0
    matching_pid = None
    
    def enum_callback(hwnd, _):
        nonlocal found_rect, windows_checked, candidate_windows, matching_pid
        windows_checked += 1
        
        if not _is_candidate_window(hwnd):
            return True  # Continue enumeration
        
        candidate_windows += 1
        
        try:
            # Get the process ID for this window
            _, window_pid = win32process.GetWindowThreadProcessId(hwnd)
            
            if window_pid in pids_to_check:
                # Found our window!
                rect = win32gui.GetWindowRect(hwnd)
                found_rect = rect
                matching_pid = window_pid
                window_title = win32gui.GetWindowText(hwnd)
                
                pid_info = f"PID={window_pid}"
                if window_pid != pid:
                    pid_info += f" (child of {pid})"
                
                print(f"  ✓ Found matching window (HWND={hwnd}, {pid_info}, Title='{window_title}')")
                return False  # Stop enumeration
        except Exception as e:
            print(f"  ⚠ Error checking window HWND={hwnd}: {e}")
            pass
        
        return True  # Continue enumeration
    
    print(f"→ Enumerating windows to find PID {pid}...")
    
    try:
        # Enumerate all top-level windows
        win32gui.EnumWindows(enum_callback, None)
    except Exception as e:
        print(f"✗ ERROR: Failed during window enumeration")
        print(f"  Exception type: {type(e).__name__}")
        print(f"  Details: {e}")
        import traceback
        traceback.print_exc()
        return None
    
    print(f"  Checked {windows_checked} total windows, {candidate_windows} were candidates")
    
    if found_rect is None:
        print(f"✗ ERROR: Could not find window for PID {pid}")
        if not check_children:
            print(f"  💡 Tip: This might be a multi-process application.")
            print(f"     Try enabling child process search.")
        else:
            print(f"  Checked {len(pids_to_check)} processes in the process tree")
        print(f"  Possible reasons:")
        print(f"  - Window hasn't been created yet (try increasing wait time)")
        print(f"  - Window was closed immediately after launch")
        print(f"  - Window is minimized or hidden")
        return None
    
    return found_rect


def get_window_rect_by_title(title_keywords: list, partial_match: bool = True) -> Optional[Tuple[int, Tuple[int, int, int, int]]]:
    """
    Find a window by searching for keywords in the window title.
    
    This is a fallback method for applications that use single-instance mode,
    where the launched process might exit and windows are created by existing instances.
    
    Args:
        title_keywords: List of keywords to search for in window title (case-insensitive)
        partial_match: If True, match if ANY keyword is found; if False, match ALL keywords
        
    Returns:
        Tuple of (hwnd, rect) or None if not found
    """
    print(f"→ Searching for window by title keywords: {title_keywords}")
    
    found_windows = []
    
    def enum_callback(hwnd, _):
        if not _is_candidate_window(hwnd):
            return True
        
        try:
            title = win32gui.GetWindowText(hwnd).lower()
            
            # Check if keywords match
            if partial_match:
                # ANY keyword matches
                if any(keyword.lower() in title for keyword in title_keywords):
                    rect = win32gui.GetWindowRect(hwnd)
                    _, pid = win32process.GetWindowThreadProcessId(hwnd)
                    found_windows.append({
                        'hwnd': hwnd,
                        'title': win32gui.GetWindowText(hwnd),
                        'rect': rect,
                        'pid': pid
                    })
            else:
                # ALL keywords must match
                if all(keyword.lower() in title for keyword in title_keywords):
                    rect = win32gui.GetWindowRect(hwnd)
                    _, pid = win32process.GetWindowThreadProcessId(hwnd)
                    found_windows.append({
                        'hwnd': hwnd,
                        'title': win32gui.GetWindowText(hwnd),
                        'rect': rect,
                        'pid': pid
                    })
        except:
            pass
        
        return True
    
    try:
        win32gui.EnumWindows(enum_callback, None)
    except Exception as e:
        print(f"✗ ERROR: Window enumeration failed: {e}")
        return None
    
    if not found_windows:
        print(f"  ✗ No windows found matching keywords: {title_keywords}")
        return None
    
    # If multiple windows found, prefer the most recently active one
    # For now, just take the first one
    window = found_windows[0]
    
    print(f"  ✓ Found window: HWND={window['hwnd']}, Title='{window['title']}', PID={window['pid']}")
    
    if len(found_windows) > 1:
        print(f"  ℹ Note: Found {len(found_windows)} matching windows, using first one")
    
    return (window['hwnd'], window['rect'])


def activate_window(hwnd: int) -> bool:
    """
    Forcefully activate a window and bring it to the foreground.
    
    This function uses multiple techniques to bypass Windows foreground lock:
    1. ALT key simulation to gain foreground permission
    2. AttachThreadInput to link with foreground thread
    3. Multiple retries with different methods
    4. Verification of success
    
    Args:
        hwnd: Window handle to activate
        
    Returns:
        True if successful, False otherwise
    """
    import ctypes
    import win32api
    import win32con
    
    try:
        print(f"  → Forcefully activating window (HWND={hwnd})...")
        
        # Step 1: Restore if minimized
        if win32gui.IsIconic(hwnd):
            print(f"  → Window is minimized, restoring...")
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            time.sleep(0.3)
        
        # Step 2: Try ALT key method (most reliable)
        print(f"  → Method 1: ALT key simulation...")
        try:
            # Press ALT key to gain foreground permission
            win32api.keybd_event(win32con.VK_MENU, 0, 0, 0)
            time.sleep(0.05)
            
            # Activate window
            win32gui.SetForegroundWindow(hwnd)
            
            # Release ALT key
            time.sleep(0.05)
            win32api.keybd_event(win32con.VK_MENU, 0, win32con.KEYEVENTF_KEYUP, 0)
            
            # Verify
            time.sleep(0.1)
            if win32gui.GetForegroundWindow() == hwnd:
                window_title = win32gui.GetWindowText(hwnd)
                print(f"  ✓ Window activated (ALT method): '{window_title}'")
                return True
        except Exception as e:
            print(f"  ⚠ ALT method failed: {e}")
        
        # Step 3: Try AttachThreadInput method
        print(f"  → Method 2: Thread attachment...")
        try:
            # Get foreground window thread
            foreground_hwnd = win32gui.GetForegroundWindow()
            if foreground_hwnd:
                foreground_tid = win32process.GetWindowThreadProcessId(foreground_hwnd)[0]
                target_tid = win32process.GetWindowThreadProcessId(hwnd)[0]
                
                # Attach threads
                ctypes.windll.user32.AttachThreadInput(target_tid, foreground_tid, True)
                
                # Bring to front
                win32gui.BringWindowToTop(hwnd)
                win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
                win32gui.SetForegroundWindow(hwnd)
                
                # Detach threads
                ctypes.windll.user32.AttachThreadInput(target_tid, foreground_tid, False)
                
                # Verify
                time.sleep(0.1)
                if win32gui.GetForegroundWindow() == hwnd:
                    window_title = win32gui.GetWindowText(hwnd)
                    print(f"  ✓ Window activated (thread method): '{window_title}'")
                    return True
        except Exception as e:
            print(f"  ⚠ Thread method failed: {e}")
        
        # Step 4: Aggressive method - combine everything
        print(f"  → Method 3: Combined aggressive approach...")
        try:
            # Press ALT
            win32api.keybd_event(win32con.VK_MENU, 0, 0, 0)
            
            # Show and bring to top
            win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
            win32gui.BringWindowToTop(hwnd)
            
            # Set focus
            win32gui.SetFocus(hwnd)
            
            # Set foreground
            win32gui.SetForegroundWindow(hwnd)
            
            # Release ALT
            win32api.keybd_event(win32con.VK_MENU, 0, win32con.KEYEVENTF_KEYUP, 0)
            
            # Verify
            time.sleep(0.15)
            if win32gui.GetForegroundWindow() == hwnd:
                window_title = win32gui.GetWindowText(hwnd)
                print(f"  ✓ Window activated (combined method): '{window_title}'")
                return True
        except Exception as e:
            print(f"  ⚠ Combined method failed: {e}")
        
        # Step 5: Last resort - flash window to notify user
        print(f"  → All automatic methods failed, flashing window...")
        try:
            win32gui.FlashWindow(hwnd, True)
            print(f"  ⚠ Window activation failed, but window is flashing")
            print(f"  💡 User attention required - please click the window")
        except:
            pass
        
        return False
            
    except Exception as e:
        print(f"  ✗ ERROR: Complete failure to activate window")
        print(f"    Exception: {type(e).__name__}: {e}")
        return False


def _is_candidate_window(hwnd: int) -> bool:
    """
    Check if a window handle is a candidate for our PID lookup.
    Returns True if the window is visible, not minimized, and has non-zero size.
    
    Note: Allows negative coordinates for multi-monitor setups where secondary
    monitors can have negative x/y positions.
    """
    if not win32gui.IsWindowVisible(hwnd):
        return False
    
    if win32gui.IsIconic(hwnd):  # IsIconic returns True if minimized
        return False
    
    # Check if window has non-zero size (width and height)
    # Allow negative coordinates for multi-monitor setups
    try:
        left, top, right, bottom = win32gui.GetWindowRect(hwnd)
        width = right - left
        height = bottom - top
        
        # Only check that width and height are positive
        if width <= 0 or height <= 0:
            return False
    except Exception:
        return False
    
    return True


def show_highlight_overlay(rect: Tuple[int, int, int, int], duration: float = 2.0) -> None:
    """
    Draw a temporary red border around the given rect (left, top, right, bottom)
    using a borderless, always-on-top Tkinter window with smooth fading effect.
    Keep it visible for `duration` seconds, then close.
    """
    left, top, right, bottom = rect
    width = right - left
    height = bottom - top
    
    if width <= 0 or height <= 0:
        print(f"⚠ WARNING: Invalid window dimensions (width={width}, height={height})")
        print(f"  Rect: ({left}, {top}, {right}, {bottom})")
        print(f"  Skipping overlay display")
        return
    
    print(f"→ Creating smooth fading red border overlay (size: {width}x{height}, position: {left},{top})...")
    
    try:
        import math
        
        # Create borderless, always-on-top window
        root = tk.Tk()
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        
        # Set lower transparency to make the border more visible
        try:
            root.attributes("-alpha", 0.7)  # Increased opacity
            print(f"  ✓ Semi-transparency enabled (70% opacity)")
        except Exception as e:
            print(f"  ⚠ Transparency not supported: {e}")
            pass
        
        # Create canvas for drawing
        canvas = tk.Canvas(root, bg="black", highlightthickness=0)
        canvas.pack(fill=tk.BOTH, expand=True)
        
        # Draw red border rectangle with thicker lines
        border_width = 8
        
        # Create the rectangle
        rect_id = canvas.create_rectangle(
            border_width,
            border_width,
            width - border_width,
            height - border_width,
            outline="#FF0000",  # Pure bright red
            width=border_width,
            fill=""
        )
        
        # Position the window
        root.geometry(f"{width}x{height}+{left}+{top}")
        print(f"  ✓ Overlay window created with smooth fading effect, displaying for {duration}s...")
        
        # Smooth fading effect variables
        start_time = time.time()
        frame_interval = 16  # ~60 FPS (16ms per frame)
        
        def smooth_fade():
            elapsed = time.time() - start_time
            
            if elapsed < duration:
                # Use sine wave for smooth pulsing effect
                # Complete 2 full cycles during the duration
                cycles = 2.0
                progress = (elapsed / duration) * cycles * 2 * math.pi
                
                # Sine wave oscillates between -1 and 1
                # Map it to brightness: 0.3 (dark red) to 1.0 (bright red)
                brightness = 0.65 + 0.35 * math.sin(progress)
                
                # Convert brightness to RGB hex color
                red_value = int(255 * brightness)
                color = f"#{red_value:02x}0000"
                
                # Update the rectangle color
                canvas.itemconfig(rect_id, outline=color)
                
                # Schedule next frame
                root.after(frame_interval, smooth_fade)
            else:
                # Duration complete - destroy window
                root.destroy()
        
        # Start the smooth fading animation
        root.after(50, smooth_fade)
        
        # Show the overlay
        root.mainloop()
        print(f"  ✓ Overlay closed")
        
    except Exception as e:
        print(f"✗ ERROR: Failed to show overlay window")
        print(f"  Exception type: {type(e).__name__}")
        print(f"  Details: {e}")
        import traceback
        traceback.print_exc()


def find_pattern_in_screenshot(
    screenshot_path: Path,
    template_path: Path,
    window_rect: Tuple[int, int, int, int],
    threshold: float = 0.8,
) -> Optional[Tuple[int, int]]:
    """
    Find a template pattern in a saved screenshot image.
    
    Args:
        screenshot_path: Path to the saved screenshot file
        template_path: Path to the template/logo image to find
        window_rect: Original window coordinates (left, top, right, bottom) for coordinate conversion
        threshold: Matching confidence threshold (0.0 to 1.0)
    
    Returns:
        Tuple of (x, y) screen coordinates of the pattern center, or None if not found
    """
    print(f"→ Starting template matching on saved screenshot...")
    print(f"  Screenshot: {screenshot_path.name}")
    print(f"  Template: {template_path.name}")
    
    # Check if files exist
    if not screenshot_path.exists():
        print(f"✗ ERROR: Screenshot file not found at: {screenshot_path.absolute()}")
        return None
    
    if not template_path.exists():
        print(f"ℹ Template file not found at: {template_path.absolute()}")
        print(f"  Please place your logo.png file in the templates/ folder")
        return None
    
    left, top, right, bottom = window_rect
    
    # Load screenshot image
    try:
        print(f"→ Loading screenshot image...")
        screenshot_bgr = cv2.imread(str(screenshot_path), cv2.IMREAD_COLOR)
        
        if screenshot_bgr is None:
            print(f"✗ ERROR: Failed to load screenshot: {screenshot_path}")
            return None
        
        height, width = screenshot_bgr.shape[:2]
        print(f"  ✓ Screenshot loaded: {width}x{height} pixels")
        
    except Exception as e:
        print(f"✗ ERROR: Failed to load screenshot")
        print(f"  Exception: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return None
    
    # Load template
    try:
        print(f"→ Loading template image...")
        template = cv2.imread(str(template_path), cv2.IMREAD_COLOR)
        
        if template is None:
            print(f"✗ ERROR: Failed to load template: {template_path}")
            print(f"  Make sure the file is a valid PNG/JPG image")
            return None
        
        template_height, template_width = template.shape[:2]
        print(f"  ✓ Template loaded: {template_width}x{template_height} pixels")
        
        # Validate template size
        if template_width > width or template_height > height:
            print(f"✗ ERROR: Template is larger than screenshot")
            print(f"  Template: {template_width}x{template_height}")
            print(f"  Screenshot: {width}x{height}")
            return None
            
    except Exception as e:
        print(f"✗ ERROR: Failed to load template")
        print(f"  Exception: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return None
    
    # Perform template matching
    try:
        print(f"→ Performing template matching...")
        print(f"  Method: TM_CCOEFF_NORMED")
        print(f"  Threshold: {threshold}")
        
        result = cv2.matchTemplate(screenshot_bgr, template, cv2.TM_CCOEFF_NORMED)
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
        
        print(f"  ✓ Matching complete")
        print(f"    Best match confidence: {max_val:.4f} (range: 0.0 to 1.0)")
        
    except Exception as e:
        print(f"✗ ERROR: Template matching failed")
        print(f"  Exception: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return None
    
    if max_val < threshold:
        print(f"✗ No confident match found")
        print(f"  Best confidence {max_val:.4f} is below threshold {threshold}")
        print(f"  Try lowering the threshold or use a different template image")
        return None
    
    # Calculate center coordinates in screen space
    match_left, match_top = max_loc
    center_x = left + match_left + template_width // 2
    center_y = top + match_top + template_height // 2
    
    print(f"✓ Pattern found!")
    print(f"  Match confidence: {max_val:.4f}")
    print(f"  Match position in screenshot: ({match_left}, {match_top})")
    print(f"  Pattern center in screen coordinates: ({center_x}, {center_y})")
    
    return (center_x, center_y)


def check_dependencies():
    """
    Check if all required dependencies are available.
    """
    print("→ Checking dependencies...")
    missing_deps = []
    
    # Check each dependency
    deps_to_check = [
        ("cv2", "opencv-python"),
        ("numpy", "numpy"),
        ("pyautogui", "pyautogui"),
        ("win32gui", "pywin32"),
        ("win32process", "pywin32"),
    ]
    
    for module_name, package_name in deps_to_check:
        try:
            __import__(module_name)
            print(f"  ✓ {package_name}")
        except ImportError:
            print(f"  ✗ {package_name} - NOT INSTALLED")
            if package_name not in [dep[1] for dep in missing_deps]:
                missing_deps.append((module_name, package_name))
    
    if missing_deps:
        print(f"\n✗ ERROR: Missing required dependencies:")
        for _, package_name in missing_deps:
            print(f"  - {package_name}")
        print(f"\nPlease install them using:")
        packages = " ".join(set([pkg for _, pkg in missing_deps]))
        print(f"  pip install {packages}")
        return False
    
    print(f"  ✓ All dependencies are installed\n")
    return True


def main(app_mode: str = "cmd"):
    """
    Main demonstration workflow with configurable application.
    
    Args:
        app_mode: Application mode - "cmd" or "comet" (default: "cmd")
    
    Workflow:
        1. Check dependencies
        2. Get application configuration
        3. Find and launch application
        4. Find application window using PID
        5. Show red border overlay
        6. Take screenshot
        7. Perform template matching
        8. Move mouse to pattern location
    """
    # Get configuration for the selected app
    config = CONFIGS.get(app_mode)
    if not config:
        print(f"✗ ERROR: Unknown application mode '{app_mode}'")
        print(f"  Available modes: {list(CONFIGS.keys())}")
        return
    
    print("=" * 60)
    print(f"Windows Image-based UI Automation - {config.app_name}")
    print("=" * 60)
    print()
    
    # Check dependencies first
    if not check_dependencies():
        print("\n" + "=" * 60)
        print("Demo cannot run - missing dependencies")
        print("=" * 60)
        return
    
    # Step 1: Find application path
    print(f"[1/5] Locating {config.app_name}...")
    app_path = get_application_path(config)
    
    if not app_path:
        print(f"\n✗ ERROR: Could not find {config.app_name}")
        print("=" * 60)
        return
    
    print()
    
    # Step 2: Launch application
    print(f"[2/5] Launching {config.app_name}...")
    try:
        pid = launch_application(app_path, config)
    except Exception as e:
        print(f"\n✗ Failed to launch {config.app_name}: {e}")
        return
    
    # Wait for window to be created
    # GUI applications like browsers need more time to create windows
    wait_time = 5.0 if not config.is_console_app else 2.0
    print(f"→ Waiting {wait_time} seconds for window creation...")
    time.sleep(wait_time)
    print()
    
    # Step 3: Find window rectangle (with retry)
    print(f"[3/5] Finding {config.app_name} window...")
    rect = None
    max_retries = 5 if config.check_child_processes else 3
    
    for attempt in range(1, max_retries + 1):
        print(f"  Attempt {attempt}/{max_retries}...")
        
        # For multi-process apps, give extra time for child processes to spawn
        if config.check_child_processes and attempt == 1:
            print(f"  → Waiting extra 3 seconds for child processes to spawn...")
            time.sleep(3.0)
        
        rect = get_window_rect_from_pid(pid, check_children=config.check_child_processes)
        
        if rect is not None:
            break
        
        if attempt < max_retries:
            retry_wait = 2.0 if config.check_child_processes else 1.0
            print(f"  → Retrying in {retry_wait} second(s)...")
            time.sleep(retry_wait)
    
    if rect is None:
        # Try fallback: search by window title
        if config.window_title_keywords:
            print()
            print(f"💡 PID-based search failed. Trying fallback: window title search...")
            result = get_window_rect_by_title(config.window_title_keywords)
            
            if result:
                hwnd, rect = result
                print(f"✓ Found window using title fallback!")
            else:
                print(f"✗ Title-based search also failed")
    
    if rect is None:
        print(f"✗ Could not find window for {config.app_name} after all attempts")
        print("  The window may not have been created yet, or was closed.")
        return
    
    left, top, right, bottom = rect
    print(f"✓ Window found: ({left}, {top}, {right}, {bottom})")
    print(f"  Size: {right - left}x{bottom - top}")
    print()
    
    # Step 3.5: Activate window (bring to front and focus)
    print(f"[3.5/5] Activating {config.app_name} window...")
    if 'hwnd' in locals():  # If we have HWND from title search
        activate_window(hwnd)
    else:
        # If found by PID, we need to get HWND first
        print("  ℹ Window found by PID, HWND not available for activation")
    print()
    
    # Step 4: Show red border overlay
    print("[4/5] Showing smooth fading red border overlay...")
    print(f"  → Watch the {config.app_name} window - a smooth pulsing red border will appear!")
    show_highlight_overlay(rect, duration=2.0)
    print()
    
    # Step 4.5: Take screenshot of the window
    print(f"[4.5/5] Taking screenshot of the {config.app_name} window...")
    screenshot_path = None
    try:
        from datetime import datetime
        
        # Create screenshots directory
        screenshots_dir = Path("screenshots")
        screenshots_dir.mkdir(exist_ok=True)
        
        # Generate filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        app_name_safe = config.app_name.replace(" ", "_").lower()
        screenshot_filename = f"{app_name_safe}_{timestamp}.png"
        screenshot_path = screenshots_dir / screenshot_filename
        
        # Get window region
        left, top, right, bottom = rect
        width = right - left
        height = bottom - top
        
        print(f"  → Capturing region ({left}, {top}, {width}, {height})...")
        
        # Use MSS for better multi-monitor support
        with mss() as sct:
            # Define monitor region
            monitor = {
                "left": left,
                "top": top,
                "width": width,
                "height": height
            }
            
            # Capture screenshot
            sct_img = sct.grab(monitor)
            
            # Convert to PIL Image (MSS uses BGRA format)
            screenshot = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
        
        # Get actual captured resolution
        actual_width, actual_height = screenshot.size
        print(f"  → Captured resolution: {actual_width}x{actual_height} pixels")
        
        # Save screenshot with highest quality
        screenshot.save(
            str(screenshot_path),
            format='PNG',
            compress_level=1,
            optimize=False
        )
        
        print(f"  ✓ Screenshot saved to: {screenshot_path.absolute()}")
        print(f"    File size: {screenshot_path.stat().st_size / 1024:.1f} KB")
        
    except Exception as e:
        print(f"  ✗ ERROR: Failed to save screenshot")
        print(f"    Exception: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        screenshot_path = None
    
    print()
    
    # Step 5: Template matching using saved screenshot
    print(f"[5/5] Searching for '{config.logo_filename}' pattern in screenshot...")
    
    if screenshot_path is None or not screenshot_path.exists():
        print("  ✗ Cannot perform template matching - screenshot not available")
        print()
        print("=" * 60)
        print("Demo completed with errors")
        print("=" * 60)
        return
    
    # Create templates directory if it doesn't exist
    templates_dir = Path("templates")
    templates_dir.mkdir(exist_ok=True)
    
    # Use logo filename from config
    logo_path = templates_dir / config.logo_filename
    
    # Perform pattern matching on the saved screenshot
    coords = find_pattern_in_screenshot(
        screenshot_path=screenshot_path,
        template_path=logo_path,
        window_rect=rect,
        threshold=config.match_threshold
    )
    
    print()
    
    if coords is None:
        print(f"ℹ '{config.logo_filename}' pattern not found in screenshot")
        print(f"  To test this feature:")
        print(f"  1. Open the screenshot: {screenshot_path.absolute()}")
        print(f"  2. Crop a small recognizable part you want to find")
        print(f"  3. Save it as: {logo_path.absolute()}")
        print(f"  4. Run the script again with --app {app_mode}")
        print()
        print("=" * 60)
        print("Demo completed - ready for testing!")
        print("=" * 60)
        return
    
    # Step 6: Move mouse to the found pattern
    print(f"[5.5/5] Moving mouse to pattern location...")
    x, y = coords
    
    try:
        print(f"  → Target coordinates: ({x}, {y})")
        print(f"  → Moving mouse with 0.5s animation...")
        
        # Move mouse smoothly to the target
        pyautogui.moveTo(x, y, duration=0.5)
        
        print(f"  ✓ Mouse moved to pattern center!")
        
        # Optional: Click at the location (commented out for safety)
        # pyautogui.click()
        # print(f"  ✓ Clicked at pattern location")
        
    except Exception as e:
        print(f"  ✗ ERROR: Failed to move mouse")
        print(f"    Exception: {type(e).__name__}: {e}")
    
    print()
    print("=" * 60)
    print(f"✓ Demo completed successfully!")
    print(f"✓ Pattern found and mouse positioned!")
    print("=" * 60)


if __name__ == "__main__":
    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description="Windows Image-based UI Automation Demo",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python demo_image_ui.py              # Run with cmd.exe (default)
  python demo_image_ui.py --app cmd    # Run with cmd.exe
  python demo_image_ui.py --app comet  # Run with Comet Browser
        """
    )
    
    parser.add_argument(
        "--app",
        choices=list(CONFIGS.keys()),
        default="cmd",
        help="Application to automate (default: cmd)"
    )
    
    args = parser.parse_args()
    
    # Run main with selected application mode
    main(app_mode=args.app)
