#! /usr/bin/env python3
# -*- coding: utf-8 -*-
"""
系统级适配工具 (跨平台支持)
处理免打扰模式 (DND) 切换
"""

import atexit
import os
import sys
import subprocess

class SystemUtils:
    """操作系统相关工具类"""

    _dnd_active = False
    _windows_previous = None  # 开启免打扰前的注册表值，None 表示原本不存在

    @staticmethod
    def restore_dnd():
        """若本程序开启了免打扰，则恢复系统通知（可重复调用）"""
        SystemUtils.set_dnd_mode(False)

    @staticmethod
    def set_dnd_mode(enabled: bool):
        """
        切换系统免打扰模式
        Args:
            enabled: True = 开启免打扰 (禁止弹窗), False = 恢复正常 (允许弹窗)
        """
        if enabled == SystemUtils._dnd_active:
            return  # 状态未变化，避免覆盖用户自己的通知设置
        SystemUtils._dnd_active = enabled
        SystemUtils._apply(enabled)

    @staticmethod
    def _apply(enabled: bool):
        """按平台执行切换"""
        platform = sys.platform
        
        if platform == "win32":
            SystemUtils._set_windows_dnd(enabled)
        elif platform == "darwin":
            SystemUtils._set_macos_dnd(enabled)
        elif platform == "linux":
            SystemUtils._set_linux_dnd(enabled)

    @staticmethod
    def _set_windows_dnd(enabled: bool):
        """Windows 实现: 修改注册表控制通知开关"""
        try:
            import winreg
            path = r"Software\Microsoft\Windows\CurrentVersion\Notifications\Settings"
            name = "NOC_GLOBAL_SETTING_TOASTS_ENABLED"
            access = winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, access) as key:
                if enabled:
                    # 记住用户原来的设置，结束时原样恢复
                    try:
                        SystemUtils._windows_previous = winreg.QueryValueEx(key, name)[0]
                    except FileNotFoundError:
                        SystemUtils._windows_previous = None
                    winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, 0)
                elif SystemUtils._windows_previous is None:
                    try:
                        winreg.DeleteValue(key, name)  # 原本没有该值，即默认启用通知
                    except FileNotFoundError:
                        pass
                else:
                    winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, SystemUtils._windows_previous)
        except Exception as e:
            print(f"Windows DND Error: {e}")

    @staticmethod
    def _set_macos_dnd(enabled: bool):
        """macOS 实现: 通过 AppleScript 或 Shortcuts 切换专注模式"""
        try:
            # 常见方案: 模拟快捷键或使用命令行
            # 这里的方案是使用 AppleScript 控制通知中心 (Monterey+)
            state = "true" if enabled else "false"
            script = f'tell application "System Events" to set do not disturb to {state}'
            subprocess.run(['osascript', '-e', script], capture_output=True)
        except Exception as e:
            print(f"macOS DND Error: {e}")

    @staticmethod
    def _set_linux_dnd(enabled: bool):
        """Linux 实现: 仅支持 GNOME 桌面环境"""
        try:
            state = "false" if enabled else "true"
            subprocess.run([
                'gsettings', 'set', 'org.gnome.desktop.notifications', 
                'show-banners', state
            ], capture_output=True)
        except Exception as e:
            print(f"Linux/GNOME DND Error: {e}")


# 兜底：异常退出解释器时也恢复系统通知
atexit.register(SystemUtils.restore_dnd)
