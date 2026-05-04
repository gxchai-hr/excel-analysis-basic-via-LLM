"""
程序入口 - 启动Excel数据分析工具
Windows 高DPI适配：在导入GUI库之前设置
"""

import sys
import ctypes

# Windows高DPI适配：必须在导入GUI库之前设置
if sys.platform == "win32":
    try:
        # Windows 8.1+：Per-Monitor DPI感知
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            # Windows 7/8：系统DPI感知
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

import customtkinter as ctk
from gui import ExcelAnalyzerGUI


def main():
    """主函数"""
    app = ExcelAnalyzerGUI()
    app.run()


if __name__ == "__main__":
    main()
