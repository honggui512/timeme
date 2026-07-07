import sys      # 导入系统模块，用于获取命令行参数和系统路径信息
import os       # 导入操作系统模块，用于文件路径操作和目录管理

# 将当前文件所在目录添加到Python路径的最前面，确保能正确导入项目子模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui.main_window import MainWindow        # 从ui包导入主窗口类，这是应用程序的核心界面
from PyQt6.QtWidgets import QApplication    # 导入Qt应用程序类，用于创建和管理应用程序实例
from PyQt6.QtGui import QIcon               # 导入Qt图标类，用于设置应用程序和窗口图标


def get_resource_path(relative_path):
    """获取资源文件路径，兼容开发模式和PyInstaller打包后的运行模式"""
    try:
        # 打包后，PyInstaller会将资源文件放在临时目录sys._MEIPASS中
        base_path = sys._MEIPASS
    except Exception:
        # 开发模式下，资源文件在当前脚本所在目录
        base_path = os.path.dirname(os.path.abspath(__file__))
    # 将基础路径与相对路径拼接，返回完整的资源文件路径
    return os.path.join(base_path, relative_path)


def main() -> int:
    """应用程序入口函数，负责初始化和启动整个应用"""
    # 创建Qt应用程序实例，传入空列表作为命令行参数
    app = QApplication([])
    # 设置应用程序名称，用于窗口标题和任务栏显示
    app.setApplicationName("时间工具")
    # 设置组织名称，用于配置文件存储等场景
    app.setOrganizationName("Codex")
    
    # 使用get_resource_path函数获取图标文件的完整路径
    icon_path = get_resource_path("icon.ico")
    # 如果图标文件存在，设置应用程序级别的图标
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    
    # 创建主窗口实例，这是应用程序的主界面
    window = MainWindow()
    # 如果图标文件存在，设置窗口级别的图标
    if os.path.exists(icon_path):
        window.setWindowIcon(QIcon(icon_path))
    # 显示主窗口
    window.show()
    # 启动Qt事件循环，等待用户交互，返回退出码
    return app.exec()


# 判断脚本是否是直接运行（而非被导入），如果是则执行main函数并退出
if __name__ == "__main__":
    raise SystemExit(main())
