"""
系统配置管理模块
"""

from pathlib import Path
from typing import Dict, Any, Optional
try:
    from pydantic import BaseSettings, Field
except ImportError:
    # 兼容旧版本pydantic
    from pydantic import BaseModel as BaseSettings, Field
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class DatabaseConfig(BaseSettings):
    """数据库配置"""
    host: str = Field(default="localhost", env="DB_HOST")
    port: int = Field(default=5432, env="DB_PORT")
    username: str = Field(default="postgres", env="DB_USERNAME")
    password: str = Field(default="", env="DB_PASSWORD")
    database: str = Field(default="ai_stock", env="DB_DATABASE")
    
    # SQLite配置（默认使用）
    sqlite_path: str = Field(default="data/ai_stock.db", env="SQLITE_PATH")
    
    @property
    def sqlite_url(self) -> str:
        return f"sqlite:///{self.sqlite_path}"
    
    @property
    def postgres_url(self) -> str:
        return f"postgresql://{self.username}:{self.password}@{self.host}:{self.port}/{self.database}"

class DataSourceConfig(BaseSettings):
    """数据源配置"""
    # Tushare配置
    tushare_token: Optional[str] = Field(default=None, env="TUSHARE_TOKEN")
    
    # AkShare配置（通常不需要token）
    akshare_enabled: bool = Field(default=True, env="AKSHARE_ENABLED")
    
    # Yahoo Finance配置
    yfinance_enabled: bool = Field(default=True, env="YFINANCE_ENABLED")
    
    # 数据更新频率（秒）
    realtime_update_interval: int = Field(default=5, env="REALTIME_UPDATE_INTERVAL")
    daily_update_time: str = Field(default="15:30", env="DAILY_UPDATE_TIME")

class AIModelConfig(BaseSettings):
    """AI模型配置"""
    # 模型存储路径
    model_storage_path: str = Field(default="data/models", env="MODEL_STORAGE_PATH")
    
    # 训练参数
    train_test_split: float = Field(default=0.8, env="TRAIN_TEST_SPLIT")
    validation_split: float = Field(default=0.2, env="VALIDATION_SPLIT")
    
    # 随机森林参数
    rf_n_estimators: int = Field(default=100, env="RF_N_ESTIMATORS")
    rf_max_depth: Optional[int] = Field(default=None, env="RF_MAX_DEPTH")
    
    # XGBoost参数
    xgb_n_estimators: int = Field(default=100, env="XGB_N_ESTIMATORS")
    xgb_learning_rate: float = Field(default=0.1, env="XGB_LEARNING_RATE")
    
    # LSTM参数
    lstm_sequence_length: int = Field(default=60, env="LSTM_SEQUENCE_LENGTH")
    lstm_hidden_size: int = Field(default=50, env="LSTM_HIDDEN_SIZE")
    lstm_num_layers: int = Field(default=2, env="LSTM_NUM_LAYERS")

class TradingConfig(BaseSettings):
    """交易配置"""
    # 初始资金
    initial_capital: float = Field(default=100000.0, env="INITIAL_CAPITAL")
    
    # 风险控制
    max_position_size: float = Field(default=0.1, env="MAX_POSITION_SIZE")  # 单个股票最大仓位
    max_total_position: float = Field(default=0.95, env="MAX_TOTAL_POSITION")  # 总仓位上限
    stop_loss_pct: float = Field(default=0.05, env="STOP_LOSS_PCT")  # 止损百分比
    
    # 交易费用
    commission_rate: float = Field(default=0.0003, env="COMMISSION_RATE")  # 佣金费率
    min_commission: float = Field(default=5.0, env="MIN_COMMISSION")  # 最小佣金
    
    # 模拟交易
    simulation_mode: bool = Field(default=True, env="SIMULATION_MODE")

class SystemConfig(BaseSettings):
    """系统配置"""
    # 项目根目录
    project_root: Path = Path(__file__).parent.parent.parent.parent
    
    # 日志配置
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_file: str = Field(default="logs/ai_stock.log", env="LOG_FILE")
    
    # GUI配置
    gui_theme: str = Field(default="dark", env="GUI_THEME")
    gui_language: str = Field(default="zh_CN", env="GUI_LANGUAGE")
    
    # 缓存配置
    cache_enabled: bool = Field(default=True, env="CACHE_ENABLED")
    cache_ttl: int = Field(default=300, env="CACHE_TTL")  # 缓存过期时间（秒）
    
    # 并发配置
    max_workers: int = Field(default=4, env="MAX_WORKERS")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

# 全局配置实例
db_config = DatabaseConfig()
data_config = DataSourceConfig()
ai_config = AIModelConfig()
trading_config = TradingConfig()
system_config = SystemConfig()

def get_config() -> Dict[str, Any]:
    """获取所有配置"""
    return {
        "database": db_config.dict(),
        "data_source": data_config.dict(),
        "ai_model": ai_config.dict(),
        "trading": trading_config.dict(),
        "system": system_config.dict(),
    }

def update_config(section: str, **kwargs) -> None:
    """更新配置"""
    global db_config, data_config, ai_config, trading_config, system_config
    
    config_map = {
        "database": db_config,
        "data_source": data_config,
        "ai_model": ai_config,
        "trading": trading_config,
        "system": system_config,
    }
    
    if section in config_map:
        config_obj = config_map[section]
        for key, value in kwargs.items():
            if hasattr(config_obj, key):
                setattr(config_obj, key, value) 