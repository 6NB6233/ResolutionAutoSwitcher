import ctypes
import os
import time
import psutil
import configparser
import sys
from ctypes import wintypes

# ============================================================
#  燕云十六声 · 分辨率自动管家（通用版）
#  支持自定义分辨率、刷新率、启动器路径、进程名
#  使用前请编辑 config.ini 配置文件
# ============================================================

def load_config():
    """加载配置文件"""
    config = configparser.ConfigParser()
    
    # 尝试多个路径查找 config.ini
    possible_paths = [
        os.path.join(os.path.dirname(sys.executable), 'config.ini'),
        os.path.join(os.getcwd(), 'config.ini'),
        'config.ini'
    ]
    
    config_path = None
    for path in possible_paths:
        if os.path.exists(path):
            config_path = path
            break
    
    if config_path is None:
        print("=" * 60)
        print("  ❌ 错误：未找到 config.ini 配置文件！")
        print("=" * 60)
        print("\n请确保 config.ini 和本程序在同一目录下。")
        print("\n配置文件模板：")
        print("-" * 60)
        print("""[Display]
game_width = 1920
game_height = 1200
restore_width = 3200
restore_height = 2000
refresh_rate = 165

[Paths]
launcher_path = E:\\Games\\yysls\\Win32\\deploy\\launcher.exe

[Process]
target_exe = launcher.exe

[Advanced]
wait_timeout = 30
monitor_interval = 2
""")
        print("-" * 60)
        input("\n按回车退出...")
        sys.exit(1)
    
    config.read(config_path, encoding='utf-8')
    return config

def set_resolution(width, height, bits=32, freq=165):
    """切换分辨率"""
    class DEVMODEW(ctypes.Structure):
        _fields_ = [
            ("dmDeviceName", ctypes.c_wchar * 32),
            ("dmSpecVersion", ctypes.c_ushort),
            ("dmDriverVersion", ctypes.c_ushort),
            ("dmSize", ctypes.c_ushort),
            ("dmDriverExtra", ctypes.c_ushort),
            ("dmFields", ctypes.c_ulong),
            ("dmOrientation", ctypes.c_short),
            ("dmPaperSize", ctypes.c_short),
            ("dmPaperLength", ctypes.c_short),
            ("dmPaperWidth", ctypes.c_short),
            ("dmScale", ctypes.c_short),
            ("dmCopies", ctypes.c_short),
            ("dmDefaultSource", ctypes.c_short),
            ("dmPrintQuality", ctypes.c_short),
            ("dmColor", ctypes.c_short),
            ("dmDuplex", ctypes.c_short),
            ("dmYResolution", ctypes.c_short),
            ("dmTTOption", ctypes.c_short),
            ("dmCollate", ctypes.c_short),
            ("dmFormName", ctypes.c_wchar * 32),
            ("dmLogPixels", ctypes.c_ushort),
            ("dmBitsPerPel", ctypes.c_ulong),
            ("dmPelsWidth", ctypes.c_ulong),
            ("dmPelsHeight", ctypes.c_ulong),
            ("dmDisplayFlags", ctypes.c_ulong),
            ("dmDisplayFrequency", ctypes.c_ulong),
            ("dmICMMethod", ctypes.c_ulong),
            ("dmICMIntent", ctypes.c_ulong),
            ("dmMediaType", ctypes.c_ulong),
            ("dmDitherType", ctypes.c_ulong),
            ("dmReserved1", ctypes.c_ulong),
            ("dmReserved2", ctypes.c_ulong),
            ("dmPanningWidth", ctypes.c_ulong),
            ("dmPanningHeight", ctypes.c_ulong),
        ]
    
    dm = DEVMODEW()
    dm.dmSize = ctypes.sizeof(DEVMODEW)
    dm.dmPelsWidth = width
    dm.dmPelsHeight = height
    dm.dmBitsPerPel = bits
    dm.dmDisplayFrequency = freq
    dm.dmFields = 0x80000 | 0x40000 | 0x100000 | 0x200000
    
    result = ctypes.windll.user32.ChangeDisplaySettingsW(ctypes.byref(dm), 0x00000004)
    if result != 0:
        dm.dmDisplayFrequency = 60
        result = ctypes.windll.user32.ChangeDisplaySettingsW(ctypes.byref(dm), 0x00000004)
    return result == 0

def is_process_running(name):
    """检查进程是否存在"""
    for proc in psutil.process_iter(['name']):
        try:
            if proc.info['name'] and proc.info['name'].lower() == name.lower():
                return True
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return False

def main():
    # 加载配置
    config = load_config()
    
    # 读取配置
    game_w = config.getint('Display', 'game_width', fallback=1920)
    game_h = config.getint('Display', 'game_height', fallback=1200)
    restore_w = config.getint('Display', 'restore_width', fallback=3200)
    restore_h = config.getint('Display', 'restore_height', fallback=2000)
    refresh = config.getint('Display', 'refresh_rate', fallback=165)
    
    launcher_path = config.get('Paths', 'launcher_path', fallback='')
    target_exe = config.get('Process', 'target_exe', fallback='launcher.exe')
    wait_timeout = config.getint('Advanced', 'wait_timeout', fallback=30)
    monitor_interval = config.getint('Advanced', 'monitor_interval', fallback=2)
    
    if not launcher_path:
        print("❌ config.ini 中未设置 launcher_path！")
        input("\n按回车退出...")
        return
    
    print("=" * 60)
    print("  分辨率自动管家（通用版）")
    print("=" * 60)
    print(f"\n  游戏分辨率: {game_w}x{game_h} @{refresh}Hz")
    print(f"  恢复分辨率: {restore_w}x{restore_h} @{refresh}Hz")
    print(f"  目标进程: {target_exe}")
    print(f"  启动器路径: {launcher_path}")
    
    # 1. 切换分辨率
    print(f"\n[1] 切换分辨率 {game_w}x{game_h} @{refresh}Hz ...")
    if not set_resolution(game_w, game_h, 32, refresh):
        print("    ⚠️ 切换失败，尝试降级到60Hz...")
        if not set_resolution(game_w, game_h, 32, 60):
            print("    ❌ 分辨率切换失败")
            input("\n按回车退出...")
            return
        print("    ✅ 切换成功（60Hz）")
    else:
        print("    ✅ 切换成功")
    
    # 2. 检查目标进程是否已在运行
    if is_process_running(target_exe):
        print(f"\n[2] 检测到 {target_exe} 已在运行，直接进入监控模式")
    else:
        # 启动启动器
        print(f"\n[2] 启动启动器...")
        try:
            os.startfile(launcher_path)
            print("    ✅ 启动器已启动")
        except Exception as e:
            print(f"    ❌ 启动失败: {e}")
            print("    请检查 config.ini 中的 launcher_path")
            input("\n按回车退出...")
            return
        
        # 等待目标进程出现
        print(f"\n[3] 等待 {target_exe} 进程出现...")
        waited = 0
        while waited < wait_timeout:
            if is_process_running(target_exe):
                print("    ✅ 检测到目标进程！")
                break
            if waited % 5 == 0 and waited > 0:
                print(f"    已等待 {waited} 秒...")
            time.sleep(1)
            waited += 1
        else:
            print(f"    ⚠️ {wait_timeout}秒未检测到 {target_exe}")
            print("    请确认 config.ini 中的 target_exe 是否正确")
            input("\n按回车退出...")
            return
    
    # 4. 监控目标进程
    print(f"\n[4] 监控中... 关闭 {target_exe} 后将自动恢复分辨率")
    print("    (按 Ctrl+C 可强制退出)")
    print("-" * 60)
    
    try:
        while True:
            if not is_process_running(target_exe):
                break
            time.sleep(monitor_interval)
    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断，分辨率未恢复")
        input("\n按回车退出...")
        return
    
    # 5. 恢复分辨率
    print(f"\n[5] {target_exe} 已关闭，恢复分辨率 {restore_w}x{restore_h} @{refresh}Hz ...")
    if not set_resolution(restore_w, restore_h, 32, refresh):
        print("    ⚠️ 切换失败，尝试降级到60Hz...")
        if not set_resolution(restore_w, restore_h, 32, 60):
            print("    ❌ 恢复失败，请手动设置分辨率")
        else:
            print("    ✅ 分辨率已恢复（60Hz）")
    else:
        print("    ✅ 分辨率已恢复")
    
    print("\n" + "=" * 60)
    print("  完成！按回车退出")
    input()

if __name__ == "__main__":
    main()