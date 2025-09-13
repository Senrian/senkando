"""
日志工具模块
"""

import sys
from pathlib import Path
from loguru import logger
from ..config.settings import system_config

def setup_logger(debug: bool = False):
    """设置日志系统"""
    
    # 移除默认处理器
    logger.remove()
    
    # 设置日志级别
    log_level = "DEBUG" if debug else system_config.log_level
    
    # 控制台输出
    logger.add(
        sys.stdout,
        level=log_level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
               "<level>{level: <8}</level> | "
               "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
               "<level>{message}</level>",
        colorize=True
    )
    
    # 文件输出
    log_file = Path(system_config.log_file)
    log_file.parent.mkdir(parents=True, exist_ok=True)
    
    logger.add(
        str(log_file),
        level=log_level,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        rotation="10 MB",
        retention="30 days",
        compression="zip",
        encoding="utf-8"
    )
    
    logger.info(f"日志系统初始化完成，级别: {log_level}")
    return logger 