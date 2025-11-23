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

import cv2
import numpy as np
import pyautogui
import tkinter as tk
import win32gui
import win32process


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


def _is_candidate_window(hwnd: int) -> bool:
    """
    Check if a window handle is a candidate for our PID lookup.
    Returns True if the window is visible, not minimized, and has non-zero size.
    """
    if not win32gui.IsWindowVisible(hwnd):
        return False
    
    if win32gui.IsIconic(hwnd):  # IsIconic returns True if minimized
        return False
    
    # Check if window has non-zero size
    try:
        left, top, right, bottom = win32gui.GetWindowRect(hwnd)
        if right - left <= 0 or bottom - top <= 0:
            return False
    except Exception:
        return False
    
    return True


def get_window_rect_from_pid(pid: int) -> Optional[Tuple[int, int, int, int]]:
    """
    Use Win32 APIs (pywin32) to find a visible, non-minimized top-level window
    whose process ID matches `pid`.
    Return (left, top, right, bottom) in screen coordinates, or None if not found.
    """
    found_rect = None
    windows_checked = 0
    candidate_windows = 0
    
    def enum_callback(hwnd, _):
        nonlocal found_rect, windows_checked, candidate_windows
        windows_checked += 1
        
        if not _is_candidate_window(hwnd):
            return True  # Continue enumeration
        
        candidate_windows += 1
        
        try:
            # Get the process ID for this window
            _, window_pid = win32process.GetWindowThreadProcessId(hwnd)
            
            if window_pid == pid:
                # Found our window!
                rect = win32gui.GetWindowRect(hwnd)
                found_rect = rect
                window_title = win32gui.GetWindowText(hwnd)
                print(f"  ✓ Found matching window (HWND={hwnd}, Title='{window_title}')")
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
        print(f"  Possible reasons:")
        print(f"  - Window hasn't been created yet (try increasing wait time)")
        print(f"  - Window was closed immediately after launch")
        print(f"  - Window is minimized or hidden")
        return None
    
    return found_rect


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


def main():
    """
    Main demonstration workflow:
    1. Check dependencies
    2. Launch cmd.exe and get PID
    3. Find the cmd.exe window using PID
    4. Show red border overlay
    5. Attempt placeholder template matching
    """
    print("=" * 60)
    print("Windows Image-based UI Automation Demo")
    print("=" * 60)
    print()
    
    # Check dependencies first
    if not check_dependencies():
        print("\n" + "=" * 60)
        print("Demo cannot run - missing dependencies")
        print("=" * 60)
        return
    
    # Step 1: Launch cmd.exe
    print("[1/4] Launching cmd.exe...")
    pid = launch_cmd()
    
    # Wait for window to be created
    wait_time = 2.0
    print(f"→ Waiting {wait_time} seconds for window creation...")
    time.sleep(wait_time)
    print()
    
    # Step 2: Find window rectangle (with retry)
    print("[2/4] Finding cmd.exe window...")
    rect = None
    max_retries = 3
    
    for attempt in range(1, max_retries + 1):
        print(f"  Attempt {attempt}/{max_retries}...")
        rect = get_window_rect_from_pid(pid)
        
        if rect is not None:
            break
        
        if attempt < max_retries:
            print(f"  → Retrying in 1 second...")
            time.sleep(1.0)
    
    if rect is None:
        print("✗ Could not find window for cmd.exe after all retries")
        print("  The window may not have been created yet, or was closed.")
        return
    
    left, top, right, bottom = rect
    print(f"✓ Window found: ({left}, {top}, {right}, {bottom})")
    print(f"  Size: {right - left}x{bottom - top}")
    print()
    
    # Step 3: Show red border overlay
    print("[3/4] Showing smooth fading red border overlay...")
    print("  → Watch the cmd.exe window - a smooth pulsing red border will appear!")
    show_highlight_overlay(rect, duration=2.0)  # 2 seconds with smooth fading
    print()
    
    # Step 3.5: Take screenshot of the window
    print("[3.5/5] Taking screenshot of the cmd.exe window...")
    screenshot_path = None
    try:
        from datetime import datetime
        
        # Create screenshots directory
        screenshots_dir = Path("screenshots")
        screenshots_dir.mkdir(exist_ok=True)
        
        # Generate filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        screenshot_filename = f"cmd_window_{timestamp}.png"
        screenshot_path = screenshots_dir / screenshot_filename
        
        # Take screenshot of the window region
        left, top, right, bottom = rect
        width = right - left
        height = bottom - top
        
        print(f"  → Capturing region ({left}, {top}, {width}, {height})...")
        screenshot = pyautogui.screenshot(region=(left, top, width, height))
        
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
    
    # Step 4: Template matching using saved screenshot
    print("[4/5] Searching for logo pattern in screenshot...")
    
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
    
    # Use hardcoded logo.png filename
    logo_path = templates_dir / "logo.png"
    
    # Perform pattern matching on the saved screenshot
    coords = find_pattern_in_screenshot(
        screenshot_path=screenshot_path,
        template_path=logo_path,
        window_rect=rect,
        threshold=0.8  # Slightly lower threshold for better matching
    )
    
    print()
    
    if coords is None:
        print("ℹ Logo pattern not found in screenshot")
        print(f"  To test this feature:")
        print(f"  1. Open the screenshot: {screenshot_path.absolute()}")
        print(f"  2. Crop a small recognizable part (like an icon or text)")
        print(f"  3. Save it as: {logo_path.absolute()}")
        print(f"  4. Run the script again")
        print()
        print("=" * 60)
        print("Demo completed - ready for logo testing!")
        print("=" * 60)
        return
    
    # Step 5: Move mouse to the found pattern
    print("[5/5] Moving mouse to pattern location...")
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
    print("Demo completed successfully!")
    print("Pattern found and mouse positioned!")
    print("=" * 60)


if __name__ == "__main__":
    main()
