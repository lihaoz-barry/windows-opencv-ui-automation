"""
诊断脚本：可视化模板匹配过程
展示OpenCV如何匹配模板，以及为什么会失败
"""
import cv2
import numpy as np
from pathlib import Path

def diagnose_template_matching():
    """诊断模板匹配问题"""
    
    # 文件路径
    screenshot_path = Path("screenshots/comet_browser_20251122_231627.png")
    template_path = Path("templates/comet_Assistant_Unactive.png")
    
    print("=" * 60)
    print("OpenCV 模板匹配诊断")
    print("=" * 60)
    print()
    
    # 加载图像
    print("1. 加载图像...")
    screenshot = cv2.imread(str(screenshot_path))
    template = cv2.imread(str(template_path))
    
    if screenshot is None:
        print(f"✗ 无法加载截图: {screenshot_path}")
        return
    
    if template is None:
        print(f"✗ 无法加载模板: {template_path}")
        return
    
    # 显示尺寸
    screenshot_h, screenshot_w = screenshot.shape[:2]
    template_h, template_w = template.shape[:2]
    
    print(f"  截图尺寸: {screenshot_w}x{screenshot_h}")
    print(f"  模板尺寸: {template_w}x{template_h}")
    print()
    
    # 检查颜色通道
    print("2. 检查颜色信息...")
    print(f"  截图: {screenshot.shape[2]} 通道 (BGR)")
    print(f"  模板: {template.shape[2]} 通道 (BGR)")
    
    # 计算平均颜色
    screenshot_mean = screenshot.mean(axis=(0,1))
    template_mean = template.mean(axis=(0,1))
    
    print(f"  截图平均BGR: {screenshot_mean}")
    print(f"  模板平均BGR: {template_mean}")
    print()
    
    # 模板匹配
    print("3. 执行模板匹配...")
    result = cv2.matchTemplate(screenshot, template, cv2.TM_CCOEFF_NORMED)
    min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
    
    print(f"  最佳匹配confidence: {max_val:.6f}")
    print(f"  最差匹配confidence: {min_val:.6f}")
    print(f"  最佳匹配位置: {max_loc}")
    print()
    
    # 分析结果
    print("4. 分析...")
    
    if max_val < 0.01:
        print("  ✗ confidence接近0 - 说明模板与截图完全不匹配")
        print()
        print("  可能原因：")
        print("  - 模板图片来自不同的窗口/应用")
        print("  - 模板图片分辨率不同")
        print("  - 模板图片内容在当前截图中不存在")
        print("  - 模板和截图的颜色/亮度差异巨大")
    elif max_val < 0.5:
        print("  ⚠ confidence较低 - 模板可能不太匹配")
    elif max_val < 0.8:
        print("  ℹ confidence中等 - 可能需要降低阈值")
    else:
        print("  ✓ confidence很高 - 匹配成功！")
    
    print()
    print("5. 建议...")
    print("  OpenCV模板匹配需要：")
    print("  ✓ 模板必须是截图的**精确子区域**")
    print("  ✓ 模板和截图必须有相同的缩放比例")
    print("  ✓ 模板和截图的颜色/亮度应该相似")
    print()
    print("  如何创建正确的模板：")
    print("  1. 打开刚保存的截图")
    print("  2. 用画图工具选择想要匹配的区域")
    print("  3. 裁剪并保存（不要调整大小！）")
    print("  4. 确保保存的是PNG格式")
    print()
    
    # 保存可视化结果
    try:
        # 在最佳匹配位置绘制矩形
        top_left = max_loc
        bottom_right = (top_left[0] + template_w, top_left[1] + template_h)
        
        # 复制截图用于绘制
        result_img = screenshot.copy()
        
        # 绘制最佳匹配位置（即使confidence很低）
        cv2.rectangle(result_img, top_left, bottom_right, (0, 0, 255), 2)
        
        # 添加confidence文本
        text = f"Best: {max_val:.3f}"
        cv2.putText(result_img, text, (top_left[0], top_left[1] - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
        
        # 保存结果
        output_path = Path("screenshots/template_match_visualization.png")
        cv2.imwrite(str(output_path), result_img)
        
        print(f"6. 可视化结果已保存到:")
        print(f"   {output_path.absolute()}")
        print(f"   (红框表示最佳匹配位置，即使confidence很低)")
        
    except Exception as e:
        print(f"  保存可视化失败: {e}")

if __name__ == "__main__":
    diagnose_template_matching()
