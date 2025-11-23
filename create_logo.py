"""
Quick script to create a logo.png from the latest screenshot
"""
from pathlib import Path
from PIL import Image

# Find the latest screenshot
screenshots_dir = Path("screenshots")
screenshots = list(screenshots_dir.glob("*.png"))

if not screenshots:
    print("No screenshots found!")
    exit(1)

latest_screenshot = max(screenshots, key=lambda p: p.stat().st_mtime)
print(f"Using screenshot: {latest_screenshot}")

# Load the screenshot
img = Image.open(latest_screenshot)
width, height = img.size
print(f"Screenshot size: {width}x{height}")

# Crop a small region from top-left corner (should contain some recognizable element)
# Adjust these coordinates based on what you want to match
crop_left = 20
crop_top = 20
crop_right = 120  # 100 pixels wide
crop_bottom = 70  # 50 pixels tall

logo = img.crop((crop_left, crop_top, crop_right, crop_bottom))
print(f"Logo size: {logo.size}")

# Save as logo.png
templates_dir = Path("templates")
templates_dir.mkdir(exist_ok=True)
logo_path = templates_dir / "logo.png"
logo.save(logo_path)

print(f"✓ Logo saved to: {logo_path.absolute()}")
print(f"  This logo was cropped from screenshot coordinates:")
print(f"  ({crop_left}, {crop_top}) to ({crop_right}, {crop_bottom})")
