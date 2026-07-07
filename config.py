import os               # 导入操作系统模块，用于文件路径操作和目录管理
import sys              # 导入系统模块，用于判断是否为PyInstaller打包后的运行模式
import configparser     # 导入配置文件解析模块，用于读写INI格式的配置文件
from dataclasses import dataclass  # 导入数据类装饰器，用于定义配置数据结构


# 默认配置字典，当配置文件不存在或读取失败时使用这些默认值
DEFAULT_CONFIG = {
    "countdown_duration_ms": 25 * 60 * 1000,  # 默认倒计时时长：25分钟，转换为毫秒
    "mode": "stopwatch",                       # 默认模式：秒表（stopwatch），可选值为countdown（倒计时）
    "window_x": 100,                           # 默认窗口左上角X坐标：100像素
    "window_y": 100,                           # 默认窗口左上角Y坐标：100像素
    "window_width": 320,                       # 默认窗口宽度：320像素
    "window_height": 360,                      # 默认窗口高度：360像素
    "font_size": 36,                           # 默认时间显示字体大小：36号
    "always_on_top": False,                    # 默认不置顶：False表示窗口不始终显示在最上层
}


def get_config_dir():
    """获取配置文件所在目录，兼容开发模式和PyInstaller打包后的运行模式"""
    # 判断是否为打包后的可执行文件（sys.frozen属性在打包后会被设置）
    if getattr(sys, 'frozen', False):
        # 打包后：配置文件放在EXE可执行文件所在的目录
        return os.path.dirname(sys.executable)
    # 开发模式：配置文件放在当前脚本所在目录
    return os.path.dirname(os.path.abspath(__file__))


# 配置文件的完整路径，拼接配置目录和文件名config.ini
CONFIG_PATH = os.path.join(get_config_dir(), "config.ini")


@dataclass
class Config:
    """配置数据类，用于存储和管理所有用户设置的结构化数据"""
    countdown_duration_ms: int = 25 * 60 * 1000  # 倒计时时长，单位毫秒，默认25分钟
    mode: str = "stopwatch"                       # 当前模式，stopwatch表示秒表，countdown表示倒计时
    window_x: int = 100                           # 窗口左上角X坐标
    window_y: int = 100                           # 窗口左上角Y坐标
    window_width: int = 320                       # 窗口宽度
    window_height: int = 360                      # 窗口高度
    font_size: int = 36                           # 时间显示字体大小
    always_on_top: bool = False                    # 是否始终置顶显示


def load_config() -> Config:
    """从config.ini文件加载配置，返回Config对象，如果读取失败则返回默认配置"""
    # 创建默认配置对象，所有属性使用默认值
    config = Config()
    
    # 判断配置文件是否存在
    if os.path.exists(CONFIG_PATH):
        try:
            # 创建configparser配置解析器实例
            cp = configparser.ConfigParser()
            # 读取配置文件，使用UTF-8编码支持中文
            cp.read(CONFIG_PATH, encoding="utf-8")
            
            # 判断配置文件中是否包含settings节
            if "settings" in cp:
                # 获取settings节的引用
                s = cp["settings"]
                # 读取各项配置，使用getint/get/getboolean方法获取，不存在则使用默认值
                config.countdown_duration_ms = s.getint("countdown_duration_ms", DEFAULT_CONFIG["countdown_duration_ms"])
                config.mode = s.get("mode", DEFAULT_CONFIG["mode"])
                config.window_x = s.getint("window_x", DEFAULT_CONFIG["window_x"])
                config.window_y = s.getint("window_y", DEFAULT_CONFIG["window_y"])
                config.window_width = s.getint("window_width", DEFAULT_CONFIG["window_width"])
                config.window_height = s.getint("window_height", DEFAULT_CONFIG["window_height"])
                config.font_size = s.getint("font_size", DEFAULT_CONFIG["font_size"])
                config.always_on_top = s.getboolean("always_on_top", DEFAULT_CONFIG["always_on_top"])
        except Exception as e:
            # 读取配置失败时打印错误信息，继续使用默认配置
            print(f"Failed to load config: {e}")
    
    # 返回配置对象（可能是默认配置，也可能是从文件读取的配置）
    return config


def save_config(config: Config) -> None:
    """将Config对象保存到config.ini文件，确保用户设置在应用重启后不会丢失"""
    try:
        # 创建configparser配置解析器实例
        cp = configparser.ConfigParser()
        # 设置settings节的各项配置，将Config对象的属性转换为字符串存入字典
        cp["settings"] = {
            "countdown_duration_ms": str(config.countdown_duration_ms),
            "mode": config.mode,
            "window_x": str(config.window_x),
            "window_y": str(config.window_y),
            "window_width": str(config.window_width),
            "window_height": str(config.window_height),
            "font_size": str(config.font_size),
            "always_on_top": str(config.always_on_top),
        }
        
        # 以写入模式打开配置文件，使用UTF-8编码
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            # 将配置写入文件
            cp.write(f)
    except Exception as e:
        # 保存配置失败时打印错误信息
        print(f"Failed to save config: {e}")
