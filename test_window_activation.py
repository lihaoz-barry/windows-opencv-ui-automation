"""
测试窗口激活功能
"""
import win32gui
import win32con
import time

def activate_window_test():
    """测试找到Comet窗口并激活"""
    
    print("=" * 60)
    print("窗口激活测试")
    print("=" * 60)
    print()
    
    # 查找Comet窗口
    print("1. 查找Comet窗口...")
    comet_hwnd = None
    
    def enum_callback(hwnd, _):
        nonlocal comet_hwnd
        if win32gui.IsWindowVisible(hwnd):
            title = win32gui.GetWindowText(hwnd)
            if "comet" in title.lower():
                comet_hwnd = hwnd
                print(f"   找到: HWND={hwnd}, Title='{title}'")
                return False  # 停止枚举
        return True
    
    win32gui.EnumWindows(enum_callback, None)
    
    if not comet_hwnd:
        print("   ✗ 未找到Comet窗口")
        return
    
    print()
    print("2. 激活窗口...")
    
    try:
        # 检查窗口状态
        is_minimized = win32gui.IsIconic(comet_hwnd)
        print(f"   窗口状态: {'最小化' if is_minimized else '正常'}")
        
        # 如果最小化，先恢复
        if is_minimized:
            print("   → 恢复最小化窗口...")
            win32gui.ShowWindow(comet_hwnd, win32con.SW_RESTORE)
            time.sleep(0.2)
        
        # 激活窗口（前置并获得焦点）
        print("   → 调用 SetForegroundWindow...")
        win32gui.SetForegroundWindow(comet_hwnd)
        
        print("   ✓ 窗口已激活！")
        print()
        print("3. 验证...")
        
        # 获取当前前台窗口
        foreground_hwnd = win32gui.GetForegroundWindow()
        
        if foreground_hwnd == comet_hwnd:
            print("   ✓ 成功！Comet窗口现在是前台窗口")
            print(f"   ✓ 窗口已获得焦点（可以接收键盘输入）")
        else:
            print("   ⚠ 窗口可能未完全激活")
            print(f"   前台窗口: {foreground_hwnd}")
            print(f"   Comet窗口: {comet_hwnd}")
        
    except Exception as e:
        print(f"   ✗ 激活失败: {e}")
    
    print()
    print("=" * 60)

if __name__ == "__main__":
    activate_window_test()
