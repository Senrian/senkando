"""
事件总线系统 - 系统各模块间的通信中枢
"""

import asyncio
from typing import Dict, List, Callable, Any, Optional
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from loguru import logger
import threading
from concurrent.futures import ThreadPoolExecutor

class EventType(Enum):
    """事件类型枚举"""
    # 数据事件
    DATA_UPDATED = "data_updated"
    REALTIME_TICK = "realtime_tick"
    HISTORICAL_DATA_LOADED = "historical_data_loaded"
    
    # 模型事件
    MODEL_TRAINED = "model_trained"
    PREDICTION_MADE = "prediction_made"
    MODEL_PERFORMANCE_UPDATED = "model_performance_updated"
    
    # 交易事件
    SIGNAL_GENERATED = "signal_generated"
    ORDER_PLACED = "order_placed"
    ORDER_FILLED = "order_filled"
    ORDER_CANCELLED = "order_cancelled"
    
    # 策略事件
    STRATEGY_STARTED = "strategy_started"
    STRATEGY_STOPPED = "strategy_stopped"
    STRATEGY_SIGNAL = "strategy_signal"
    
    # 风险事件
    RISK_WARNING = "risk_warning"
    STOP_LOSS_TRIGGERED = "stop_loss_triggered"
    POSITION_LIMIT_EXCEEDED = "position_limit_exceeded"
    
    # 系统事件
    SYSTEM_STARTED = "system_started"
    SYSTEM_STOPPED = "system_stopped"
    ERROR_OCCURRED = "error_occurred"
    
    # GUI事件
    GUI_UPDATE_CHART = "gui_update_chart"
    GUI_UPDATE_PORTFOLIO = "gui_update_portfolio"
    GUI_SHOW_MESSAGE = "gui_show_message"

@dataclass
class Event:
    """事件数据结构"""
    type: EventType
    data: Dict[str, Any]
    timestamp: datetime
    source: str
    priority: int = 0  # 优先级，数字越大优先级越高
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()

class EventBus:
    """事件总线 - 单例模式"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if hasattr(self, '_initialized'):
            return
        
        self._subscribers: Dict[EventType, List[Callable]] = {}
        self._event_queue: asyncio.Queue = asyncio.Queue()
        self._running = False
        self._executor = ThreadPoolExecutor(max_workers=4)
        self._event_history: List[Event] = []
        self._max_history = 1000
        self._initialized = True
        
        logger.info("事件总线初始化完成")
    
    def subscribe(self, event_type: EventType, callback: Callable[[Event], None]) -> None:
        """订阅事件"""
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        
        self._subscribers[event_type].append(callback)
        logger.debug(f"订阅事件: {event_type.value}, 回调: {callback.__name__}")
    
    def unsubscribe(self, event_type: EventType, callback: Callable[[Event], None]) -> None:
        """取消订阅事件"""
        if event_type in self._subscribers:
            try:
                self._subscribers[event_type].remove(callback)
                logger.debug(f"取消订阅事件: {event_type.value}, 回调: {callback.__name__}")
            except ValueError:
                logger.warning(f"尝试取消未订阅的回调: {callback.__name__}")
    
    def publish(self, event_type: EventType, data: Dict[str, Any], 
                source: str = "unknown", priority: int = 0) -> None:
        """发布事件（同步）"""
        event = Event(
            type=event_type,
            data=data,
            timestamp=datetime.now(),
            source=source,
            priority=priority
        )
        
        # 添加到历史记录
        self._add_to_history(event)
        
        # 立即处理事件
        self._process_event(event)
    
    async def publish_async(self, event_type: EventType, data: Dict[str, Any], 
                           source: str = "unknown", priority: int = 0) -> None:
        """发布事件（异步）"""
        event = Event(
            type=event_type,
            data=data,
            timestamp=datetime.now(),
            source=source,
            priority=priority
        )
        
        # 添加到历史记录
        self._add_to_history(event)
        
        # 添加到队列等待处理
        await self._event_queue.put(event)
    
    def _process_event(self, event: Event) -> None:
        """处理事件"""
        if event.type in self._subscribers:
            for callback in self._subscribers[event.type]:
                try:
                    # 在线程池中执行回调，避免阻塞
                    self._executor.submit(callback, event)
                except Exception as e:
                    logger.error(f"处理事件回调时出错: {e}, 事件: {event.type.value}")
    
    async def start_async_processing(self) -> None:
        """启动异步事件处理"""
        if self._running:
            return
        
        self._running = True
        logger.info("启动异步事件处理")
        
        while self._running:
            try:
                # 等待事件，超时1秒
                event = await asyncio.wait_for(self._event_queue.get(), timeout=1.0)
                self._process_event(event)
                self._event_queue.task_done()
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"异步事件处理出错: {e}")
    
    def stop_async_processing(self) -> None:
        """停止异步事件处理"""
        self._running = False
        logger.info("停止异步事件处理")
    
    def _add_to_history(self, event: Event) -> None:
        """添加事件到历史记录"""
        self._event_history.append(event)
        
        # 保持历史记录在限制范围内
        if len(self._event_history) > self._max_history:
            self._event_history = self._event_history[-self._max_history:]
    
    def get_event_history(self, event_type: Optional[EventType] = None, 
                         limit: int = 100) -> List[Event]:
        """获取事件历史"""
        if event_type is None:
            return self._event_history[-limit:]
        else:
            filtered = [e for e in self._event_history if e.type == event_type]
            return filtered[-limit:]
    
    def get_subscribers_count(self, event_type: EventType) -> int:
        """获取事件订阅者数量"""
        return len(self._subscribers.get(event_type, []))
    
    def clear_history(self) -> None:
        """清空事件历史"""
        self._event_history.clear()
        logger.info("事件历史已清空")
    
    def shutdown(self) -> None:
        """关闭事件总线"""
        self.stop_async_processing()
        self._executor.shutdown(wait=True)
        logger.info("事件总线已关闭")

# 全局事件总线实例
event_bus = EventBus()

# 便捷函数
def subscribe(event_type: EventType, callback: Callable[[Event], None]) -> None:
    """订阅事件的便捷函数"""
    event_bus.subscribe(event_type, callback)

def publish(event_type: EventType, data: Dict[str, Any], 
           source: str = "unknown", priority: int = 0) -> None:
    """发布事件的便捷函数"""
    event_bus.publish(event_type, data, source, priority)

async def publish_async(event_type: EventType, data: Dict[str, Any], 
                       source: str = "unknown", priority: int = 0) -> None:
    """异步发布事件的便捷函数"""
    await event_bus.publish_async(event_type, data, source, priority) 