from __future__ import annotations  # 启用Python 3.10+的类型注解语法，支持前向引用

import math                        # 导入数学模块，用于计算角度和坐标
import sys                         # 导入系统模块，用于获取资源路径
import os                          # 导入操作系统模块，用于文件路径操作
from PyQt6.QtCore import Qt, QTimer, QPoint, QSize, pyqtSignal  # 导入Qt核心模块：窗口标志、定时器、坐标、信号
from PyQt6.QtGui import QPainter, QColor, QFont, QBrush, QPen, QIcon  # 导入Qt图形模块：绘图、颜色、字体、画刷、画笔、图标
from PyQt6.QtWidgets import (      # 导入Qt窗口组件
    QWidget,
    QLabel,
    QPushButton,
    QSpinBox,
    QComboBox,
    QVBoxLayout,
    QHBoxLayout,
    QDialog,
    QMessageBox,
)

# 尝试从包内导入定时器和配置（开发模式下的相对导入）
try:
    from ..timers import CountdownTimer, StopwatchTimer
    from ..config import load_config, save_config
except ImportError:  # 如果相对导入失败，从当前目录导入（直接运行模式）
    from timers import CountdownTimer, StopwatchTimer
    from config import load_config, save_config


def _get_resource_path(relative_path):
    """获取资源文件路径（内部函数），兼容开发模式和PyInstaller打包后的运行模式"""
    try:
        # 打包后，PyInstaller会将资源文件放在临时目录sys._MEIPASS中
        base_path = sys._MEIPASS
    except Exception:
        # 开发模式下，资源文件在当前脚本所在目录
        base_path = os.path.dirname(os.path.abspath(__file__))
        # 如果当前目录是ui，向上一级目录（项目根目录）
        if os.path.basename(base_path) == "ui":
            base_path = os.path.dirname(base_path)
    # 返回完整的资源文件路径
    return os.path.join(base_path, relative_path)


class MainWindow(QWidget):
    """主窗口类，管理整个应用程序的界面和逻辑"""
    def __init__(self) -> None:
        # 调用父类构造函数
        super().__init__()
        # 设置窗口标题
        self.setWindowTitle("时间工具")
        # 设置窗口最小尺寸（240x280像素）
        self.setMinimumSize(240, 280)
        # 设置窗口最大尺寸（500x550像素）
        self.setMaximumSize(500, 550)
        # 设置窗口初始尺寸（会被配置覆盖）
        self.resize(320, 360)
        
        # 设置窗口样式：无边框窗口 + 普通窗口类型
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        # 设置窗口透明背景，实现毛玻璃效果
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # 获取图标文件路径
        icon_path = _get_resource_path("icon.ico")
        # 如果图标文件存在，设置窗口图标
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))
        
        # 加载用户配置（从config.ini文件）
        self._config = load_config()
        # 设置当前模式（秒表或倒计时）
        self._current_mode = self._config.mode
        # 设置置顶状态（从配置读取）
        self._always_on_top = self._config.always_on_top
        # 拖拽相关状态：是否正在拖拽
        self._is_dragging = False
        # 拖拽开始时的鼠标位置
        self._drag_start = QPoint()
        # 拖拽开始时的窗口位置
        self._window_start_pos = QPoint()
        # 缩放相关状态：是否正在缩放
        self._is_resizing = False
        # 缩放开始时的鼠标位置
        self._resize_start = QPoint()
        # 缩放开始时的窗口大小
        self._window_start_size = QSize()
        
        # 从配置恢复窗口位置（X、Y坐标）
        self.move(self._config.window_x, self._config.window_y)
        # 从配置恢复窗口大小（宽度、高度）
        self.resize(self._config.window_width, self._config.window_height)
        
        # 构建用户界面布局
        self._build_ui()
        # 构建定时器实例（秒表和倒计时）
        self._build_timers()
        # 同步初始状态到界面
        self._sync_initial_state()
        # 恢复置顶状态（从配置）
        self._restore_always_on_top()
    
    def _build_ui(self) -> None:
        """构建用户界面布局，包括表盘、控制按钮和设置面板"""
        # 创建垂直布局作为主布局
        self._layout = QVBoxLayout(self)
        # 设置布局边距为0（无边距）
        self._layout.setContentsMargins(0, 0, 0, 0)
        # 设置布局间距为0（无间距）
        self._layout.setSpacing(0)
        
        # 创建表盘组件，传入字体大小配置
        self._watch_face = WatchFace(self, font_size=self._config.font_size)
        # 连接表盘单击信号到_on_watch_clicked方法（开始/暂停）
        self._watch_face.clicked.connect(self._on_watch_clicked)
        # 连接表盘双击信号到_on_watch_double_clicked方法（重置）
        self._watch_face.double_clicked.connect(self._on_watch_double_clicked)
        # 连接拖拽开始信号到_on_drag_start方法
        self._watch_face.drag_start.connect(self._on_drag_start)
        # 连接拖拽移动信号到_on_drag_moved方法
        self._watch_face.drag_moved.connect(self._on_drag_moved)
        # 连接拖拽结束信号到_on_drag_end方法
        self._watch_face.drag_end.connect(self._on_drag_end)
        
        # 将表盘添加到布局，占满剩余空间（权重为1）
        self._layout.addWidget(self._watch_face, 1)
        
        # 创建水平布局用于窗口控制按钮
        self._window_controls = QHBoxLayout()
        # 设置布局边距（左8、上4、右8、下4）
        self._window_controls.setContentsMargins(8, 4, 8, 4)
        # 设置布局间距（4像素）
        self._window_controls.setSpacing(4)
        
        # 创建设置按钮（显示齿轮图标⚙）
        self._btn_settings = QPushButton("⚙")
        # 设置按钮固定大小（24x24像素）
        self._btn_settings.setFixedSize(24, 24)
        # 连接按钮点击信号到_toggle_settings方法（切换设置面板显示）
        self._btn_settings.clicked.connect(self._toggle_settings)
        # 设置按钮样式
        self._style_control_btn(self._btn_settings)
        
        # 创建置顶按钮（显示钉子图标⌖）
        self._btn_on_top = QPushButton("⌖")
        # 设置按钮固定大小（24x24像素）
        self._btn_on_top.setFixedSize(24, 24)
        # 连接按钮点击信号到_toggle_always_on_top方法（切换置顶状态）
        self._btn_on_top.clicked.connect(self._toggle_always_on_top)
        # 设置按钮样式
        self._style_control_btn(self._btn_on_top)
        
        # 创建最小化按钮（显示减号−）
        self._btn_minimize = QPushButton("−")
        # 设置按钮固定大小（24x24像素）
        self._btn_minimize.setFixedSize(24, 24)
        # 连接按钮点击信号到showMinimized方法（最小化窗口）
        self._btn_minimize.clicked.connect(self.showMinimized)
        # 设置按钮样式
        self._style_control_btn(self._btn_minimize)
        
        # 创建关闭按钮（显示叉号✕）
        self._btn_close = QPushButton("✕")
        # 设置按钮固定大小（24x24像素）
        self._btn_close.setFixedSize(24, 24)
        # 连接按钮点击信号到close方法（关闭窗口）
        self._btn_close.clicked.connect(self.close)
        # 设置按钮样式
        self._style_control_btn(self._btn_close)
        
        # 将设置按钮添加到布局
        self._window_controls.addWidget(self._btn_settings)
        # 添加伸缩空间，将右侧按钮推到右边
        self._window_controls.addStretch(1)
        # 将置顶按钮添加到布局
        self._window_controls.addWidget(self._btn_on_top)
        # 将最小化按钮添加到布局
        self._window_controls.addWidget(self._btn_minimize)
        # 将关闭按钮添加到布局
        self._window_controls.addWidget(self._btn_close)
        
        # 将控制按钮布局添加到主布局
        self._layout.addLayout(self._window_controls)
        
        # 创建设置面板
        self._settings_panel = SettingsPanel(self)
        # 连接模式切换信号到_on_mode_changed方法
        self._settings_panel.mode_changed.connect(self._on_mode_changed)
        # 连接倒计时设置信号到_on_countdown_set方法
        self._settings_panel.countdown_set.connect(self._on_countdown_set)
        # 默认隐藏设置面板
        self._settings_panel.hide()
        # 将设置面板添加到主布局
        self._layout.addWidget(self._settings_panel)
    
    def _style_control_btn(self, btn: QPushButton) -> None:
        """为控制按钮设置统一样式（深色半透明背景）"""
        btn.setStyleSheet("""
            QPushButton {
                background: rgba(20, 25, 35, 0.8);
                color: rgba(255, 255, 255, 0.8);
                border: 1px solid rgba(255, 255, 255, 0.15);
                border-radius: 6px;
                font-size: 12px;
                padding: 2px;
            }
            QPushButton:hover {
                background: rgba(255, 255, 255, 0.15);
                color: white;
                border-color: rgba(255, 255, 255, 0.3);
            }
        """)
    
    def _build_timers(self) -> None:
        """构建定时器实例，创建秒表和倒计时对象"""
        # 创建秒表定时器，状态变化时调用_render_stopwatch方法更新界面
        self._stopwatch = StopwatchTimer(on_change=self._render_stopwatch)
        # 创建倒计时定时器，传入配置的时长，状态变化时调用_render_countdown更新界面，完成时调用_on_countdown_finish
        self._countdown = CountdownTimer(
            duration_ms=self._config.countdown_duration_ms,
            on_change=self._render_countdown,
            on_finish=self._on_countdown_finish
        )
    
    def _sync_initial_state(self) -> None:
        """同步初始状态到界面，确保打开软件时显示正确的初始状态"""
        # 渲染秒表初始状态
        self._render_stopwatch(self._stopwatch.get_state())
        # 设置设置面板的倒计时数值（从配置读取）
        self._settings_panel.set_countdown_value(self._countdown.duration_ms)
    
    def _render_stopwatch(self, state: dict) -> None:
        """根据秒表状态更新界面显示"""
        # 设置时间显示（格式化的时间字符串）
        self._watch_face.set_time(state["formatted"])
        # 计算并设置毫秒显示（取前两位）
        ms_str = str(state["elapsedMs"] % 1000).zfill(3)[:2]
        self._watch_face.set_ms(ms_str)
        # 计算并设置秒针位置（总秒数对60取余）
        total_seconds = state["elapsedMs"] // 1000
        self._watch_face.set_second_hand(total_seconds % 60)
        
        # 设置状态文字
        if state["running"]:
            self._watch_face.set_status("秒表运行中")
        else:
            # 如果已经过时间大于0，显示"秒表已暂停"，否则显示"点击开始"
            self._watch_face.set_status("秒表已暂停" if state["elapsedMs"] > 0 else "点击开始")
        
        # 清除警告状态（秒表模式不需要警告）
        self._watch_face.set_warning(False)
    
    def _render_countdown(self, state: dict) -> None:
        """根据倒计时状态更新界面显示"""
        # 设置时间显示（格式化的时间字符串）
        self._watch_face.set_time(state["formatted"])
        # 计算并设置毫秒显示（取前两位）
        ms_str = str(state["remainingMs"] % 1000).zfill(3)[:2]
        self._watch_face.set_ms(ms_str)
        # 计算并设置秒针位置（倒计时反向，60减去剩余秒数）
        remaining_seconds = state["remainingMs"] // 1000
        self._watch_face.set_second_hand(60 - remaining_seconds)
        
        # 设置状态文字
        if state["running"]:
            self._watch_face.set_status("倒计时运行中")
        else:
            # 如果剩余时间小于总时长，显示"倒计时已暂停"，否则显示"点击开始"
            self._watch_face.set_status("倒计时已暂停" if state["remainingMs"] < state["durationMs"] else "点击开始")
        
        # 设置警告状态（剩余时间小于等于60秒时显示警告）
        self._watch_face.set_warning(state["running"] and state["remainingMs"] <= 60000)
    
    def _on_watch_clicked(self) -> None:
        """处理表盘单击事件：开始/暂停计时"""
        if self._current_mode == "stopwatch":
            # 如果是秒表模式
            if self._stopwatch.running:
                # 如果正在运行，暂停秒表
                self._stopwatch.pause()
            else:
                # 如果未运行，开始秒表
                self._stopwatch.start()
        else:
            # 如果是倒计时模式
            if self._countdown.running:
                # 如果正在运行，暂停倒计时
                self._countdown.pause()
            else:
                # 如果未运行，开始倒计时
                self._countdown.start()
    
    def _on_watch_double_clicked(self) -> None:
        """处理表盘双击事件：重置计时"""
        if self._current_mode == "stopwatch":
            # 如果是秒表模式，重置秒表
            self._stopwatch.reset()
        else:
            # 如果是倒计时模式，重置倒计时并更新设置面板
            self._countdown.reset()
            self._settings_panel.set_countdown_value(self._countdown.duration_ms)
    
    def _on_drag_start(self, pos: QPoint) -> None:
        """处理拖拽开始事件，记录初始位置"""
        # 标记为正在拖拽
        self._is_dragging = True
        # 记录拖拽开始时的鼠标位置
        self._drag_start = pos
        # 记录拖拽开始时的窗口位置
        self._window_start_pos = self.pos()
    
    def _on_drag_moved(self, pos: QPoint) -> None:
        """处理拖拽移动事件，更新窗口位置"""
        if self._is_dragging:
            # 计算位移（当前鼠标位置 - 拖拽开始位置）
            delta = pos - self._drag_start
            # 计算新位置（初始窗口位置 + 位移）
            new_pos = self._window_start_pos + delta
            # 移动窗口到新位置
            self.move(new_pos)
    
    def _on_drag_end(self) -> None:
        """处理拖拽结束事件，重置拖拽状态"""
        # 标记为未拖拽
        self._is_dragging = False
    
    def closeEvent(self, event) -> None:
        """处理窗口关闭事件，保存用户配置到文件"""
        # 保存窗口位置（X坐标）
        self._config.window_x = self.x()
        # 保存窗口位置（Y坐标）
        self._config.window_y = self.y()
        # 保存窗口大小（宽度）
        self._config.window_width = self.width()
        # 保存窗口大小（高度）
        self._config.window_height = self.height()
        # 保存字体大小
        self._config.font_size = self._watch_face._font_size
        # 保存置顶状态
        self._config.always_on_top = self._always_on_top
        # 保存配置到文件（config.ini）
        save_config(self._config)
        # 调用父类的closeEvent，执行默认关闭逻辑
        super().closeEvent(event)
    
    def _toggle_settings(self) -> None:
        """切换设置面板显示/隐藏"""
        if self._settings_panel.isVisible():
            # 如果设置面板可见，隐藏它
            self._settings_panel.hide()
        else:
            # 如果设置面板不可见，显示它
            self._settings_panel.show()
            # 更新设置面板的模式显示（同步当前模式）
            self._settings_panel.set_mode(self._current_mode)
    
    def _toggle_always_on_top(self) -> None:
        """切换窗口置顶状态（是否始终显示在最上层）"""
        # 切换置顶状态（取反）
        self._always_on_top = not self._always_on_top
        # 获取当前窗口标志
        flags = self.windowFlags()
        if self._always_on_top:
            # 如果需要置顶，添加置顶标志
            flags |= Qt.WindowType.WindowStaysOnTopHint
            # 设置置顶按钮样式（高亮显示）
            self._btn_on_top.setStyleSheet("""
                QPushButton {
                    background: rgba(104, 225, 253, 0.25);
                    color: #68e1fd;
                    border: 1px solid rgba(104, 225, 253, 0.5);
                    border-radius: 6px;
                    font-size: 12px;
                    padding: 2px;
                }
            """)
        else:
            # 如果不需要置顶，移除置顶标志
            flags &= ~Qt.WindowType.WindowStaysOnTopHint
            # 恢复普通按钮样式
            self._style_control_btn(self._btn_on_top)
        # 应用新的窗口标志
        self.setWindowFlags(flags)
        # 重新显示窗口（应用新标志）
        self.show()
    
    def _restore_always_on_top(self) -> None:
        """从配置恢复窗口置顶状态（软件启动时调用）"""
        if self._always_on_top:
            # 如果配置中设置了置顶，添加置顶标志
            flags = self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint
            self.setWindowFlags(flags)
            # 设置置顶按钮样式（高亮显示）
            self._btn_on_top.setStyleSheet("""
                QPushButton {
                    background: rgba(104, 225, 253, 0.25);
                    color: #68e1fd;
                    border: 1px solid rgba(104, 225, 253, 0.5);
                    border-radius: 6px;
                    font-size: 12px;
                    padding: 2px;
                }
            """)
            # 重新显示窗口（应用新标志）
            self.show()
    
    def _on_mode_changed(self, mode: str) -> None:
        """处理模式切换事件（秒表↔倒计时）"""
        # 更新当前模式
        self._current_mode = mode
        # 更新配置中的模式
        self._config.mode = mode
        # 保存配置到文件
        save_config(self._config)
        # 根据新模式更新界面
        if mode == "stopwatch":
            # 如果切换到秒表模式，渲染秒表状态
            self._render_stopwatch(self._stopwatch.get_state())
        else:
            # 如果切换到倒计时模式，渲染倒计时状态
            self._render_countdown(self._countdown.get_state())
    
    def _on_countdown_set(self, duration_ms: int) -> None:
        """处理倒计时时长设置事件"""
        # 设置倒计时时长
        self._countdown.set_duration(duration_ms)
        # 更新配置中的倒计时时长
        self._config.countdown_duration_ms = duration_ms
        # 保存配置到文件
        save_config(self._config)
    
    def _on_countdown_finish(self) -> None:
        """处理倒计时完成事件，触发弹窗提示"""
        # 恢复窗口正常状态（从最小化等状态恢复）
        self.showNormal()
        # 将窗口置于顶层
        self.raise_()
        # 激活窗口（获得焦点）
        self.activateWindow()
        # 设置状态文字（提示倒计时结束）
        self._watch_face.set_status("倒计时结束！")
        # 延迟100毫秒显示通知弹窗（确保窗口已激活）
        QTimer.singleShot(100, self._show_notification)
    
    def _show_notification(self) -> None:
        """显示倒计时完成通知弹窗（显示在所有界面之上）"""
        # 创建通知组件实例
        self._notification = NotificationWidget()
        # 设置窗口样式：无边框 + 始终置顶
        self._notification.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        # 设置透明背景
        self._notification.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        # 设置弹窗固定大小（320x140像素）
        self._notification.setFixedSize(320, 140)
        
        # 创建垂直布局
        layout = QVBoxLayout(self._notification)
        # 设置布局边距（20像素）
        layout.setContentsMargins(20, 20, 20, 20)
        # 设置居中对齐
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # 创建提示标签（显示"该喝水了，该走走了~~~"）
        label = QLabel("该喝水了，\n该走走了~~~")
        # 设置标签样式
        label.setStyleSheet("""
            QLabel {
                color: #68e1fd;
                font-family: "Segoe UI", sans-serif;
                font-size: 24px;
                font-weight: bold;
                text-align: center;
                text-shadow: 0 0 20px rgba(104, 225, 253, 0.8);
            }
        """)
        # 将标签添加到布局
        layout.addWidget(label)
        
        # 创建关闭按钮（显示"知道了"）
        close_btn = QPushButton("知道了")
        # 设置按钮样式
        close_btn.setStyleSheet("""
            QPushButton {
                background: rgba(104, 225, 253, 0.2);
                border: 1px solid rgba(104, 225, 253, 0.6);
                border-radius: 8px;
                color: #68e1fd;
                padding: 10px 40px;
                font-size: 14px;
                font-weight: 600;
            }
            QPushButton:hover {
                background: rgba(104, 225, 253, 0.3);
            }
        """)
        # 连接按钮点击信号到关闭通知弹窗
        close_btn.clicked.connect(self._notification.close)
        # 将按钮添加到布局（居中对齐）
        layout.addWidget(close_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        
        # 计算弹窗居中位置（屏幕中心）
        screen_geo = self._notification.screen().geometry()
        x = (screen_geo.width() - self._notification.width()) // 2
        y = (screen_geo.height() - self._notification.height()) // 2
        # 移动弹窗到居中位置
        self._notification.move(x, y)
        
        # 显示弹窗
        self._notification.show()


class NotificationWidget(QWidget):
    """通知弹窗组件，显示倒计时完成提示，绘制圆角背景"""
    def paintEvent(self, event) -> None:
        """绘制弹窗背景（圆角矩形）"""
        # 创建QPainter实例
        painter = QPainter(self)
        # 启用抗锯齿，使边缘更平滑
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # 设置背景颜色（深色半透明，RGBA格式）
        painter.setBrush(QBrush(QColor(10, 14, 22, 240)))
        # 设置边框颜色（浅蓝色半透明）
        painter.setPen(QPen(QColor(104, 225, 253, 100), 2))
        # 绘制圆角矩形（圆角半径16像素）
        painter.drawRoundedRect(self.rect(), 16, 16)


class WatchFace(QWidget):
    """表盘组件，绘制时钟界面并处理鼠标交互（单击、双击、拖拽、缩放）"""
    # 自定义信号：单击（用于开始/暂停）
    clicked = pyqtSignal()
    # 自定义信号：双击（用于重置）
    double_clicked = pyqtSignal()
    # 自定义信号：拖拽开始
    drag_start = pyqtSignal(QPoint)
    # 自定义信号：拖拽移动
    drag_moved = pyqtSignal(QPoint)
    # 自定义信号：拖拽结束
    drag_end = pyqtSignal()
    
    def __init__(self, parent=None, font_size=36) -> None:
        # 调用父类构造函数
        super().__init__(parent)
        # 时间字符串（如 "00:00"）
        self._time_str = "00:00"
        # 毫秒字符串（如 "00"）
        self._ms_str = "00"
        # 状态字符串（如 "点击开始"）
        self._status_str = "点击开始"
        # 当前秒数（用于秒针位置）
        self._seconds = 0
        # 是否警告状态（倒计时最后60秒时为True）
        self._warning = False
        # 是否按下鼠标（用于判断拖拽）
        self._is_pressed = False
        # 按下时的全局位置
        self._press_start = QPoint()
        # 字体大小
        self._font_size = font_size
        
        # 创建更新定时器，每50毫秒刷新一次界面（20帧/秒）
        self._update_timer = QTimer(self)
        # 连接定时器超时信号到update方法（触发重绘）
        self._update_timer.timeout.connect(self.update)
        # 启动定时器
        self._update_timer.start(50)
    
    def set_time(self, time_str: str) -> None:
        """设置时间显示字符串"""
        self._time_str = time_str
    
    def set_ms(self, ms_str: str) -> None:
        """设置毫秒显示字符串"""
        self._ms_str = ms_str
    
    def set_status(self, status_str: str) -> None:
        """设置状态显示字符串"""
        self._status_str = status_str
    
    def set_second_hand(self, seconds: int) -> None:
        """设置秒针位置（0-59）"""
        self._seconds = seconds
    
    def set_warning(self, warning: bool) -> None:
        """设置警告状态（影响时间显示颜色）"""
        self._warning = warning
    
    def _is_in_resize_area(self, pos: QPoint) -> bool:
        """判断鼠标位置是否在缩放区域（右下角24像素范围内）"""
        resize_size = 24
        # 判断X坐标是否大于等于宽度减去缩放区域大小
        # 判断Y坐标是否大于等于高度减去缩放区域大小
        return (pos.x() >= self.width() - resize_size and
                pos.y() >= self.height() - resize_size)
    
    def mousePressEvent(self, event) -> None:
        """处理鼠标按下事件，记录按下状态和位置"""
        if event.button() == Qt.MouseButton.LeftButton:
            # 标记按下状态
            self._is_pressed = True
            # 记录按下时的全局位置（用于计算位移）
            self._press_start = event.globalPosition().toPoint()
            # 记录按下时的局部位置（用于判断是否在缩放区域）
            self._press_local = event.pos()
            # 判断是否在缩放区域
            self._is_resize_area = self._is_in_resize_area(self._press_local)
    
    def mouseMoveEvent(self, event) -> None:
        """处理鼠标移动事件（拖拽窗口或缩放窗口）"""
        if self._is_pressed:
            # 获取当前全局位置
            current_global = event.globalPosition().toPoint()
            # 计算位移（当前位置 - 按下位置）
            delta = current_global - self._press_start
            
            # 如果位移超过5像素，开始拖拽或缩放（避免误操作）
            if delta.manhattanLength() > 5:
                # 如果还没有开始拖拽或缩放
                if not self.parent()._is_dragging and not self.parent()._is_resizing:
                    if self._is_resize_area:
                        # 如果在缩放区域，开始缩放
                        self.parent()._is_resizing = True
                        self.parent()._resize_start = self._press_start
                        self.parent()._window_start_size = self.parent().size()
                    else:
                        # 否则开始拖拽
                        self.parent()._is_dragging = True
                        self.parent()._drag_start = self._press_start
                        self.parent()._window_start_pos = self.parent().pos()
                
                # 如果正在拖拽
                if self.parent()._is_dragging:
                    # 计算新位置（初始位置 + 位移）
                    new_pos = self.parent()._window_start_pos + delta
                    # 移动窗口
                    self.parent().move(new_pos)
                # 如果正在缩放
                elif self.parent()._is_resizing:
                    # 计算新宽度（初始宽度 + X位移，不小于最小宽度）
                    new_width = max(self.parent().minimumWidth(), self.parent()._window_start_size.width() + delta.x())
                    # 计算新高度（初始高度 + Y位移，不小于最小高度）
                    new_height = max(self.parent().minimumHeight(), self.parent()._window_start_size.height() + delta.y())
                    # 调整窗口大小
                    self.parent().resize(new_width, new_height)
    
    def mouseReleaseEvent(self, event) -> None:
        """处理鼠标释放事件，判断是否为单击并重置状态"""
        if self._is_pressed:
            # 获取当前全局位置
            current_global = event.globalPosition().toPoint()
            # 计算位移（当前位置 - 按下位置）
            delta = current_global - self._press_start
            
            # 如果位移小于等于5像素，视为单击
            if delta.manhattanLength() <= 5:
                # 发送单击信号
                self.clicked.emit()
            
            # 重置按下状态
            self._is_pressed = False
            # 重置父窗口的拖拽状态
            self.parent()._is_dragging = False
            # 重置父窗口的缩放状态
            self.parent()._is_resizing = False
    
    def mouseDoubleClickEvent(self, event) -> None:
        """处理鼠标双击事件，发送双击信号"""
        # 发送双击信号
        self.double_clicked.emit()
    
    def paintEvent(self, event) -> None:
        """绘制表盘界面（外圈、内圈、刻度、秒针、时间文字、状态文字）"""
        # 创建QPainter实例
        painter = QPainter(self)
        # 启用抗锯齿，使边缘更平滑
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # 计算表盘中心坐标（X为宽度的一半，Y为高度的一半减去20）
        center_x = self.width() / 2
        center_y = self.height() / 2 - 20
        # 计算表盘半径（取宽高中较小值减去20像素边距）
        radius = min(center_x, center_y) - 20
        
        # 绘制表盘外圈（半透明深色）
        bezel_radius = radius + 4
        painter.setBrush(QBrush(QColor(30, 38, 52, 40)))
        painter.setPen(QPen(QColor(255, 255, 255, 5), 2))
        painter.drawEllipse(QPoint(int(center_x), int(center_y)), int(bezel_radius), int(bezel_radius))
        
        # 绘制表盘内圈（稍深色半透明）
        painter.setBrush(QBrush(QColor(15, 20, 30, 50)))
        painter.setPen(QPen(QColor(255, 255, 255, 10), 1))
        painter.drawEllipse(QPoint(int(center_x), int(center_y)), int(radius), int(radius))
        
        # 绘制刻度线（共60个，每6度一个）
        for i in range(60):
            # 计算角度（转换为弧度，-90度是12点方向）
            angle = math.radians(i * 6 - 90)
            # 内圈半径（刻度线起点）
            inner_r = radius - 10
            # 外圈半径（刻度线终点，5的倍数刻度更长）
            outer_r = radius - 4 if i % 5 == 0 else radius - 7
            
            # 计算刻度线起点坐标（内圈）
            x1 = center_x + inner_r * math.cos(angle)
            y1 = center_y + inner_r * math.sin(angle)
            # 计算刻度线终点坐标（外圈）
            x2 = center_x + outer_r * math.cos(angle)
            y2 = center_y + outer_r * math.sin(angle)
            
            # 设置刻度线颜色和宽度（5的倍数刻度更粗更亮）
            if i % 5 == 0:
                painter.setPen(QPen(QColor(255, 255, 255, 60), 2))
            else:
                painter.setPen(QPen(QColor(255, 255, 255, 30), 1))
            
            # 当前秒的刻度高亮显示（浅蓝色）
            if i == self._seconds:
                painter.setPen(QPen(QColor(104, 225, 253, 150), 2))
            
            # 绘制刻度线
            painter.drawLine(int(x1), int(y1), int(x2), int(y2))
        
        # 计算秒针角度（当前秒数 * 6度 - 90度，转换为弧度）
        second_angle = math.radians(self._seconds * 6 - 90)
        # 秒针长度（半径减去18像素）
        hand_length = radius - 18
        
        # 计算秒针端点坐标
        hand_x = center_x + hand_length * math.cos(second_angle)
        hand_y = center_y + hand_length * math.sin(second_angle)
        
        # 绘制秒针（浅蓝色，3像素宽）
        painter.setPen(QPen(QColor(104, 225, 253), 3))
        painter.drawLine(int(center_x), int(center_y), int(hand_x), int(hand_y))
        
        # 绘制秒针中心点（浅蓝色圆点，半径4像素）
        painter.setBrush(QBrush(QColor(104, 225, 253)))
        painter.drawEllipse(QPoint(int(center_x), int(center_y)), 4, 4)
        
        # 设置时间字体（Segoe UI，指定大小，粗体）
        time_font_size = self._font_size
        font = QFont("Segoe UI", time_font_size, QFont.Weight.Bold)
        # 启用字体抗锯齿
        font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
        painter.setFont(font)
        
        # 设置时间颜色（警告时红色，否则白色）
        if self._warning:
            painter.setPen(QColor(255, 100, 100))
        else:
            painter.setPen(QColor(255, 255, 255))
        
        # 计算时间文字位置（居中对齐）
        time_rect = painter.fontMetrics().boundingRect(self._time_str)
        time_x = center_x - time_rect.width() / 2
        time_y = center_y + 25
        # 绘制时间文字
        painter.drawText(int(time_x), int(time_y), self._time_str)
        
        # 设置毫秒字体（时间字体的一半大小，最小10号）
        ms_font_size = max(10, int(self._font_size * 0.5))
        ms_font = QFont("Segoe UI", ms_font_size)
        painter.setFont(ms_font)
        # 设置毫秒颜色（浅蓝色）
        painter.setPen(QColor(104, 225, 253))
        # 计算毫秒文字位置（时间文字右侧，垂直居中）
        ms_rect = painter.fontMetrics().boundingRect(self._ms_str)
        ms_x = center_x + time_rect.width() / 2 + 5
        ms_y = center_y + 25 + (time_rect.height() - ms_rect.height()) / 2
        # 绘制毫秒文字（带小数点）
        painter.drawText(int(ms_x), int(ms_y), "." + self._ms_str)
        
        # 设置状态字体（时间字体的三分之一大小，最小8号）
        status_font_size = max(8, int(self._font_size * 0.3))
        status_font = QFont("Segoe UI", status_font_size)
        painter.setFont(status_font)
        # 设置状态颜色（灰色）
        painter.setPen(QColor(120, 150, 180))
        
        # 绘制右下角缩放手柄（两条斜线）
        resize_size = 20
        resize_x = self.width() - resize_size - 8
        resize_y = self.height() - resize_size - 8
        
        # 设置缩放手柄颜色（白色半透明，2像素宽）
        painter.setPen(QPen(QColor(255, 255, 255, 40), 2))
        # 绘制水平斜线
        painter.drawLine(resize_x + 4, resize_y + resize_size, resize_x + resize_size, resize_y + resize_size)
        # 绘制垂直斜线
        painter.drawLine(resize_x + resize_size, resize_y + 4, resize_x + resize_size, resize_y + resize_size)
        
        # 计算状态文字位置（居中对齐，在时间文字下方）
        status_rect = painter.fontMetrics().boundingRect(self._status_str)
        status_x = center_x - status_rect.width() / 2
        status_y = time_y + 22
        # 绘制状态文字
        painter.drawText(int(status_x), int(status_y), self._status_str)


class SettingsPanel(QWidget):
    """设置面板组件，用于切换模式（秒表/倒计时）和设置倒计时时长"""
    # 自定义信号：模式变化（发送新模式字符串）
    mode_changed = pyqtSignal(str)
    # 自定义信号：倒计时设置（发送时长毫秒数）
    countdown_set = pyqtSignal(int)
    
    def __init__(self, parent=None) -> None:
        # 调用父类构造函数
        super().__init__(parent)
        # 当前模式（默认秒表）
        self._mode = "stopwatch"
        
        # 创建垂直布局
        layout = QVBoxLayout(self)
        # 设置布局边距（14像素）
        layout.setContentsMargins(14, 14, 14, 14)
        # 设置布局间距（12像素）
        layout.setSpacing(12)
        
        # 创建头部布局（标题 + 关闭按钮）
        header = QHBoxLayout()
        # 添加标题标签（显示"设置"）
        header.addWidget(QLabel("设置"))
        # 创建关闭按钮（显示叉号✕）
        close_btn = QPushButton("✕")
        # 设置按钮固定大小（22x22像素）
        close_btn.setFixedSize(22, 22)
        # 连接按钮点击信号到hide方法（隐藏设置面板）
        close_btn.clicked.connect(self.hide)
        # 设置关闭按钮样式
        close_btn.setStyleSheet("""
            QPushButton {
                background: rgba(255, 255, 255, 0.05);
                color: rgba(255, 255, 255, 0.7);
                border: none;
                border-radius: 6px;
                font-size: 10px;
            }
        """)
        # 添加伸缩空间，将关闭按钮推到右边
        header.addStretch(1)
        # 添加关闭按钮到头部布局
        header.addWidget(close_btn)
        # 将头部布局添加到主布局
        layout.addLayout(header)
        
        # 创建模式选择布局
        mode_layout = QHBoxLayout()
        # 设置布局间距（8像素）
        mode_layout.setSpacing(8)
        
        # 创建秒表按钮
        self._btn_stopwatch = QPushButton("秒表")
        # 连接按钮点击信号到_set_mode方法（切换到秒表模式）
        self._btn_stopwatch.clicked.connect(lambda: self._set_mode("stopwatch"))
        # 创建倒计时按钮
        self._btn_countdown = QPushButton("倒计时")
        # 连接按钮点击信号到_set_mode方法（切换到倒计时模式）
        self._btn_countdown.clicked.connect(lambda: self._set_mode("countdown"))
        
        # 将秒表按钮添加到模式布局
        mode_layout.addWidget(self._btn_stopwatch)
        # 将倒计时按钮添加到模式布局
        mode_layout.addWidget(self._btn_countdown)
        # 将模式布局添加到主布局
        layout.addLayout(mode_layout)
        
        # 创建倒计时设置布局
        self._countdown_layout = QHBoxLayout()
        # 设置布局间距（6像素）
        self._countdown_layout.setSpacing(6)
        
        # 创建倒计时数值输入框（QSpinBox）
        self._countdown_value = QSpinBox()
        # 设置输入范围（1到9999）
        self._countdown_value.setRange(1, 9999)
        # 设置默认值（25分钟）
        self._countdown_value.setValue(25)
        
        # 创建倒计时单位选择框（QComboBox）
        self._countdown_unit = QComboBox()
        # 添加选项（"分钟"和"秒"）
        self._countdown_unit.addItems(["分钟", "秒"])
        
        # 创建设定按钮
        apply_btn = QPushButton("设定")
        # 连接按钮点击信号到_apply_countdown方法（应用倒计时设置）
        apply_btn.clicked.connect(self._apply_countdown)
        
        # 将数值输入框添加到倒计时布局
        self._countdown_layout.addWidget(self._countdown_value)
        # 将单位选择框添加到倒计时布局
        self._countdown_layout.addWidget(self._countdown_unit)
        # 将设定按钮添加到倒计时布局
        self._countdown_layout.addWidget(apply_btn)
        # 将倒计时布局添加到主布局
        layout.addLayout(self._countdown_layout)
        
        # 设置面板样式（全局样式）
        self.setStyleSheet("""
            QWidget {
                background: transparent;
                color: #e9eef8;
                font-family: "Segoe UI", sans-serif;
            }
            QLabel {
                font-size: 13px;
                font-weight: 600;
            }
            QPushButton {
                padding: 6px 16px;
                border-radius: 8px;
                border: 1px solid rgba(255, 255, 255, 0.1);
                background: rgba(10, 14, 22, 0.9);
                color: rgba(255, 255, 255, 0.7);
                font-size: 11px;
                font-weight: 600;
            }
            QPushButton:hover {
                background: rgba(255, 255, 255, 0.1);
            }
            QPushButton.active {
                background: rgba(104, 225, 253, 0.2);
                border-color: rgba(104, 225, 253, 0.5);
                color: #68e1fd;
            }
            QSpinBox, QComboBox {
                background: rgba(10, 14, 22, 0.9);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 8px;
                padding: 6px 8px;
                color: #e9eef8;
                font-size: 11px;
            }
        """)
    
    def set_mode(self, mode: str) -> None:
        """设置当前模式（不发送信号，仅更新界面）"""
        # 更新当前模式
        self._mode = mode
        # 更新模式按钮的样式
        self._update_mode_buttons()
    
    def _set_mode(self, mode: str) -> None:
        """设置当前模式并发送信号（通知主窗口）"""
        # 更新当前模式
        self._mode = mode
        # 更新模式按钮的样式
        self._update_mode_buttons()
        # 发送模式变化信号
        self.mode_changed.emit(mode)
    
    def _update_mode_buttons(self) -> None:
        """更新模式按钮的样式（高亮当前模式）"""
        if self._mode == "stopwatch":
            # 秒表模式：秒表按钮高亮，隐藏倒计时设置
            self._btn_stopwatch.setProperty("class", "active")
            self._btn_countdown.setProperty("class", "")
            # 移除倒计时布局（从父布局中移除）
            self._countdown_layout.setParent(None)
        else:
            # 倒计时模式：倒计时按钮高亮，显示倒计时设置
            self._btn_stopwatch.setProperty("class", "")
            self._btn_countdown.setProperty("class", "active")
            # 获取当前布局
            layout = self.layout()
            # 如果倒计时布局没有父布局，添加到主布局
            if self._countdown_layout.parent() is None:
                layout.addLayout(self._countdown_layout)
    
    def set_countdown_value(self, duration_ms: int) -> None:
        """设置倒计时数值（从毫秒转换为分钟或秒）"""
        if duration_ms % 60000 == 0:
            # 如果是整分钟（能被60000毫秒整除），显示为分钟
            self._countdown_value.setValue(duration_ms // 60000)
            self._countdown_unit.setCurrentText("分钟")
        else:
            # 否则显示为秒
            self._countdown_value.setValue(duration_ms // 1000)
            self._countdown_unit.setCurrentText("秒")
    
    def get_countdown_duration(self) -> int | None:
        """获取倒计时时长（转换为毫秒）"""
        # 获取输入框的数值
        value = self._countdown_value.value()
        # 如果数值小于等于0，返回None（无效值）
        if value <= 0:
            return None
        # 根据单位转换为毫秒
        if self._countdown_unit.currentText() == "分钟":
            return value * 60 * 1000
        return value * 1000
    
    def _apply_countdown(self) -> None:
        """应用倒计时设置，发送信号并隐藏面板"""
        # 获取倒计时时长（毫秒）
        duration = self.get_countdown_duration()
        if duration:
            # 发送倒计时设置信号
            self.countdown_set.emit(duration)
            # 隐藏设置面板
            self.hide()
