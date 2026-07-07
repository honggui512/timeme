from __future__ import annotations  # 启用Python 3.10+的类型注解语法，支持前向引用

import time                           # 导入时间模块，用于获取高精度的单调时钟
from dataclasses import dataclass, field  # 导入数据类装饰器和字段定义函数
from typing import Callable, Optional   # 导入类型提示，用于定义回调函数类型和可选类型

from PyQt6.QtCore import QTimer        # 导入Qt定时器类，用于定时触发tick更新

# 尝试从包内导入时间格式化函数（开发模式下的相对导入）
try:
    from .timer_utils import format_time
except ImportError:  # 如果相对导入失败，从当前目录导入（直接运行模式）
    from timer_utils import format_time


# 状态回调函数类型定义：接收一个状态字典作为参数，无返回值
StateCallback = Callable[[dict], None]
# 完成回调函数类型定义：无参数，无返回值
FinishCallback = Callable[[], None]


@dataclass
class BaseTimer:
    """基础定时器类（抽象类），提供通用的定时器功能，供子类继承"""
    on_change: StateCallback = field(default=lambda state: None)  # 状态变化时的回调函数，默认空操作
    on_finish: FinishCallback = field(default=lambda: None)       # 计时完成时的回调函数，默认空操作
    interval_ms: int = 250                                        # 定时器间隔，单位毫秒，默认250ms（4次/秒）
    _timer: Optional[QTimer] = field(init=False, default=None)    # 内部Qt定时器实例，初始化时为None

    def _ensure_timer(self) -> QTimer:
        """确保Qt定时器实例已创建，如果不存在则创建并配置"""
        if self._timer is None:
            # 创建Qt定时器实例
            timer = QTimer()
            # 设置定时器触发间隔（毫秒）
            timer.setInterval(self.interval_ms)
            # 将定时器超时信号连接到tick方法，每次超时时调用tick
            timer.timeout.connect(self.tick)
            # 保存定时器实例到成员变量
            self._timer = timer
        # 返回定时器实例
        return self._timer

    def start_loop(self) -> None:
        """启动定时器循环，开始定时触发tick"""
        # 获取或创建定时器实例
        timer = self._ensure_timer()
        # 如果定时器未运行，则启动它
        if not timer.isActive():
            timer.start()

    def stop_loop(self) -> None:
        """停止定时器循环，不再触发tick"""
        # 如果定时器实例存在且正在运行，则停止它
        if self._timer and self._timer.isActive():
            self._timer.stop()

    def tick(self) -> None:
        """定时器滴答回调，子类必须重写此方法实现具体的计时逻辑"""
        # 抛出未实现错误，强制子类重写
        raise NotImplementedError


class StopwatchTimer(BaseTimer):
    """秒表定时器类，用于测量经过的时间，继承自BaseTimer"""
    def __init__(self, on_change: StateCallback = lambda state: None, on_finish: FinishCallback = lambda: None):
        # 调用父类构造函数，传入回调函数
        super().__init__(on_change=on_change, on_finish=on_finish)
        self.running = False           # 是否正在运行，初始为False（未运行）
        self.elapsed_ms = 0            # 已经过的毫秒数，初始为0
        self._start_monotonic = 0.0    # 开始计时时的单调时间戳，用于高精度计时

    def start(self) -> None:
        """开始秒表计时"""
        # 如果已经在运行，直接返回，避免重复启动
        if self.running:
            return
        # 标记为运行状态
        self.running = True
        # 计算开始时间戳（考虑已经过的时间，支持暂停后继续计时）
        self._start_monotonic = time.monotonic() - (self.elapsed_ms / 1000)
        # 启动定时器循环，开始定时更新
        self.start_loop()
        # 立即执行一次tick更新状态，确保界面立即刷新
        self.tick()

    def pause(self) -> None:
        """暂停秒表计时"""
        # 如果未在运行，直接返回，避免重复暂停
        if not self.running:
            return
        # 立即执行一次tick更新状态，确保暂停时显示的时间是最新的
        self.tick()
        # 标记为暂停状态
        self.running = False
        # 停止定时器循环，不再更新时间
        self.stop_loop()
        # 通知状态变化，调用回调函数
        self.on_change(self.get_state())

    def reset(self) -> None:
        """重置秒表计时，恢复到初始状态"""
        # 标记为暂停状态
        self.running = False
        # 重置已经过时间为0
        self.elapsed_ms = 0
        # 重置开始时间戳为0
        self._start_monotonic = 0.0
        # 停止定时器循环
        self.stop_loop()
        # 通知状态变化，调用回调函数更新界面
        self.on_change(self.get_state())

    def tick(self) -> None:
        """定时器滴答回调，更新已经过时间"""
        if self.running:
            # 计算已经过的毫秒数（使用单调时钟确保高精度，不受系统时间影响）
            self.elapsed_ms = max(0, int((time.monotonic() - self._start_monotonic) * 1000))
        # 通知状态变化，调用回调函数更新界面
        self.on_change(self.get_state())

    def get_state(self) -> dict:
        """获取当前状态字典，包含运行状态、已过时间和格式化时间"""
        return {
            "running": self.running,          # 是否正在运行
            "elapsedMs": self.elapsed_ms,      # 已经过的毫秒数
            "formatted": format_time(self.elapsed_ms),  # 格式化的时间字符串（如"00:00"）
        }


class CountdownTimer(BaseTimer):
    """倒计时定时器类，从设定时间递减到0，继承自BaseTimer"""
    def __init__(self, duration_ms: int = 25 * 60 * 1000, on_change: StateCallback = lambda state: None, on_finish: FinishCallback = lambda: None):
        # 调用父类构造函数，传入回调函数
        super().__init__(on_change=on_change, on_finish=on_finish)
        self.running = False           # 是否正在运行，初始为False（未运行）
        self.duration_ms = max(1000, int(duration_ms))  # 总时长（至少1秒，避免无效值）
        self.remaining_ms = self.duration_ms  # 剩余时间，初始等于总时长
        self._end_monotonic = 0.0      # 结束时间的单调时间戳，用于高精度计时

    def set_duration(self, duration_ms: int) -> None:
        """设置倒计时时长（毫秒），会重置当前状态"""
        # 标准化时长，确保至少1秒
        normalized = max(1000, int(duration_ms))
        # 更新总时长
        self.duration_ms = normalized
        # 重置剩余时间为总时长
        self.remaining_ms = normalized
        # 标记为暂停状态
        self.running = False
        # 重置结束时间戳
        self._end_monotonic = 0.0
        # 停止定时器循环
        self.stop_loop()
        # 通知状态变化，调用回调函数更新界面
        self.on_change(self.get_state())

    def start(self) -> None:
        """开始倒计时"""
        # 如果已经在运行，直接返回，避免重复启动
        if self.running:
            return
        # 如果剩余时间为0，重置为总时长
        if self.remaining_ms <= 0:
            self.remaining_ms = self.duration_ms
        # 标记为运行状态
        self.running = True
        # 计算结束时间戳（当前单调时间 + 剩余时间）
        self._end_monotonic = time.monotonic() + (self.remaining_ms / 1000)
        # 启动定时器循环，开始定时更新
        self.start_loop()
        # 立即执行一次tick更新状态，确保界面立即刷新
        self.tick()

    def pause(self) -> None:
        """暂停倒计时"""
        # 如果未在运行，直接返回，避免重复暂停
        if not self.running:
            return
        # 立即执行一次tick更新状态，确保暂停时显示的时间是最新的
        self.tick()
        # 标记为暂停状态
        self.running = False
        # 停止定时器循环，不再更新时间
        self.stop_loop()
        # 通知状态变化，调用回调函数更新界面
        self.on_change(self.get_state())

    def reset(self) -> None:
        """重置倒计时，恢复到初始状态"""
        # 标记为暂停状态
        self.running = False
        # 重置剩余时间为总时长
        self.remaining_ms = self.duration_ms
        # 重置结束时间戳
        self._end_monotonic = 0.0
        # 停止定时器循环
        self.stop_loop()
        # 通知状态变化，调用回调函数更新界面
        self.on_change(self.get_state())

    def tick(self) -> None:
        """定时器滴答回调，更新剩余时间，判断是否完成"""
        # 如果未在运行，直接返回
        if not self.running:
            return

        # 计算剩余毫秒数（使用单调时钟确保高精度）
        self.remaining_ms = max(0, int((self._end_monotonic - time.monotonic()) * 1000))

        # 如果剩余时间为0，计时完成
        if self.remaining_ms == 0:
            # 标记为暂停状态
            self.running = False
            # 停止定时器循环
            self.stop_loop()
            # 通知状态变化，调用回调函数更新界面
            self.on_change(self.get_state())
            # 调用完成回调函数，触发完成逻辑（如弹窗提示）
            self.on_finish()
            # 返回，避免继续执行
            return

        # 通知状态变化，调用回调函数更新界面
        self.on_change(self.get_state())

    def get_state(self) -> dict:
        """获取当前状态字典，包含运行状态、总时长、剩余时间和格式化时间"""
        return {
            "running": self.running,           # 是否正在运行
            "durationMs": self.duration_ms,     # 总时长（毫秒）
            "remainingMs": self.remaining_ms,   # 剩余时间（毫秒）
            "formatted": format_time(self.remaining_ms),  # 格式化的时间字符串（如"00:00"）
        }
