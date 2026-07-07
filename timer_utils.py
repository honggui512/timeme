def pad(value: int) -> str:
    """将数字补零到两位数，如 5 -> "05"，用于时间格式化"""
    # 使用f-string格式化，02d表示两位数，不足两位时前面补零
    return f"{value:02d}"


def format_time(total_ms: int) -> str:
    """将毫秒转换为格式化的时间字符串，支持HH:MM:SS和MM:SS两种格式
    
    Args:
        total_ms: 总毫秒数
        
    Returns:
        格式化的时间字符串，格式为 "HH:MM:SS"（有小时时）或 "MM:SS"（无小时时）
    """
    # 确保毫秒数不为负数，使用max函数取0和输入值中的较大值
    safe_ms = max(0, int(total_ms))
    # 将毫秒转换为总秒数（除以1000取整）
    total_seconds = safe_ms // 1000
    # 计算秒数（总秒数对60取余）
    seconds = total_seconds % 60
    # 计算总分钟数（总秒数除以60取整）
    total_minutes = total_seconds // 60
    # 计算分钟数（总分钟数对60取余）
    minutes = total_minutes % 60
    # 计算小时数（总分钟数除以60取整）
    hours = total_minutes // 60

    # 判断是否有小时数，如果有则格式化为HH:MM:SS
    if hours > 0:
        return f"{pad(hours)}:{pad(minutes)}:{pad(seconds)}"

    # 如果没有小时数，格式化为MM:SS
    return f"{pad(total_minutes)}:{pad(seconds)}"
