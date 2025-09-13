"""
数据存储模块 - 数据持久化存储
"""

import sqlite3
import pandas as pd
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime
from loguru import logger

from ..config.settings import db_config

class DataStorage:
    """数据存储管理器"""
    
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or db_config.sqlite_path
        self.ensure_database()
    
    def ensure_database(self):
        """确保数据库存在并创建必要的表"""
        db_file = Path(self.db_path)
        db_file.parent.mkdir(parents=True, exist_ok=True)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # 创建股票数据表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS stock_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    date TEXT NOT NULL,
                    open REAL,
                    high REAL,
                    low REAL,
                    close REAL,
                    volume INTEGER,
                    amount REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(symbol, date)
                )
            ''')
            
            # 创建预测结果表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    model_name TEXT NOT NULL,
                    prediction_date TEXT NOT NULL,
                    predicted_price REAL,
                    confidence REAL,
                    actual_price REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 创建交易记录表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    side TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    price REAL NOT NULL,
                    amount REAL NOT NULL,
                    commission REAL DEFAULT 0,
                    strategy TEXT,
                    trade_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
            logger.info(f"数据库初始化完成: {self.db_path}")
    
    def save_stock_data(self, symbol: str, data: pd.DataFrame) -> bool:
        """保存股票数据"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # 准备数据
                data_to_save = data.copy()
                data_to_save['symbol'] = symbol
                
                # 确保日期格式正确
                if 'date' in data_to_save.columns:
                    data_to_save['date'] = pd.to_datetime(data_to_save['date']).dt.strftime('%Y-%m-%d')
                
                # 选择需要保存的列
                columns = ['symbol', 'date', 'open', 'high', 'low', 'close', 'volume', 'amount']
                available_columns = [col for col in columns if col in data_to_save.columns]
                
                # 保存数据（使用replace模式避免重复）
                data_to_save[available_columns].to_sql(
                    'stock_data', 
                    conn, 
                    if_exists='append', 
                    index=False,
                    method='multi'
                )
                
                logger.info(f"保存 {symbol} 股票数据 {len(data_to_save)} 条记录")
                return True
                
        except Exception as e:
            logger.error(f"保存股票数据失败: {e}")
            return False
    
    def load_stock_data(self, symbol: str, start_date: Optional[str] = None, 
                       end_date: Optional[str] = None) -> pd.DataFrame:
        """加载股票数据"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                query = "SELECT * FROM stock_data WHERE symbol = ?"
                params = [symbol]
                
                if start_date:
                    query += " AND date >= ?"
                    params.append(start_date)
                
                if end_date:
                    query += " AND date <= ?"
                    params.append(end_date)
                
                query += " ORDER BY date"
                
                df = pd.read_sql_query(query, conn, params=params)
                
                if not df.empty:
                    df['date'] = pd.to_datetime(df['date'])
                
                logger.debug(f"加载 {symbol} 股票数据 {len(df)} 条记录")
                return df
                
        except Exception as e:
            logger.error(f"加载股票数据失败: {e}")
            return pd.DataFrame()
    
    def save_prediction(self, symbol: str, model_name: str, prediction_date: str,
                       predicted_price: float, confidence: float, 
                       actual_price: Optional[float] = None) -> bool:
        """保存预测结果"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO predictions 
                    (symbol, model_name, prediction_date, predicted_price, confidence, actual_price)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (symbol, model_name, prediction_date, predicted_price, confidence, actual_price))
                
                conn.commit()
                logger.info(f"保存预测结果: {symbol} {model_name} {predicted_price}")
                return True
                
        except Exception as e:
            logger.error(f"保存预测结果失败: {e}")
            return False
    
    def load_predictions(self, symbol: Optional[str] = None, 
                        model_name: Optional[str] = None) -> pd.DataFrame:
        """加载预测结果"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                query = "SELECT * FROM predictions WHERE 1=1"
                params = []
                
                if symbol:
                    query += " AND symbol = ?"
                    params.append(symbol)
                
                if model_name:
                    query += " AND model_name = ?"
                    params.append(model_name)
                
                query += " ORDER BY created_at DESC"
                
                df = pd.read_sql_query(query, conn, params=params)
                logger.debug(f"加载预测结果 {len(df)} 条记录")
                return df
                
        except Exception as e:
            logger.error(f"加载预测结果失败: {e}")
            return pd.DataFrame()
    
    def save_trade(self, symbol: str, side: str, quantity: int, price: float,
                   commission: float = 0, strategy: Optional[str] = None) -> bool:
        """保存交易记录"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                amount = quantity * price
                
                cursor.execute('''
                    INSERT INTO trades 
                    (symbol, side, quantity, price, amount, commission, strategy)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (symbol, side, quantity, price, amount, commission, strategy))
                
                conn.commit()
                logger.info(f"保存交易记录: {symbol} {side} {quantity}@{price}")
                return True
                
        except Exception as e:
            logger.error(f"保存交易记录失败: {e}")
            return False
    
    def load_trades(self, symbol: Optional[str] = None, 
                   strategy: Optional[str] = None) -> pd.DataFrame:
        """加载交易记录"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                query = "SELECT * FROM trades WHERE 1=1"
                params = []
                
                if symbol:
                    query += " AND symbol = ?"
                    params.append(symbol)
                
                if strategy:
                    query += " AND strategy = ?"
                    params.append(strategy)
                
                query += " ORDER BY trade_time DESC"
                
                df = pd.read_sql_query(query, conn, params=params)
                logger.debug(f"加载交易记录 {len(df)} 条记录")
                return df
                
        except Exception as e:
            logger.error(f"加载交易记录失败: {e}")
            return pd.DataFrame()
    
    def get_available_symbols(self) -> List[str]:
        """获取可用的股票代码列表"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT DISTINCT symbol FROM stock_data ORDER BY symbol")
                symbols = [row[0] for row in cursor.fetchall()]
                return symbols
                
        except Exception as e:
            logger.error(f"获取股票代码列表失败: {e}")
            return []
    
    def get_data_info(self, symbol: str) -> Dict[str, Any]:
        """获取数据信息"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # 获取数据统计
                cursor.execute('''
                    SELECT 
                        COUNT(*) as record_count,
                        MIN(date) as start_date,
                        MAX(date) as end_date,
                        MIN(created_at) as first_created,
                        MAX(created_at) as last_updated
                    FROM stock_data 
                    WHERE symbol = ?
                ''', (symbol,))
                
                result = cursor.fetchone()
                
                if result and result[0] > 0:
                    return {
                        'symbol': symbol,
                        'record_count': result[0],
                        'start_date': result[1],
                        'end_date': result[2],
                        'first_created': result[3],
                        'last_updated': result[4]
                    }
                else:
                    return {'symbol': symbol, 'record_count': 0}
                    
        except Exception as e:
            logger.error(f"获取数据信息失败: {e}")
            return {'symbol': symbol, 'record_count': 0}
    
    def cleanup_old_data(self, days_to_keep: int = 365) -> bool:
        """清理旧数据"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # 计算截止日期
                cutoff_date = (datetime.now() - pd.Timedelta(days=days_to_keep)).strftime('%Y-%m-%d')
                
                # 删除旧的股票数据
                cursor.execute("DELETE FROM stock_data WHERE date < ?", (cutoff_date,))
                stock_deleted = cursor.rowcount
                
                # 删除旧的预测数据
                cursor.execute("DELETE FROM predictions WHERE prediction_date < ?", (cutoff_date,))
                pred_deleted = cursor.rowcount
                
                conn.commit()
                
                logger.info(f"清理完成: 删除 {stock_deleted} 条股票数据, {pred_deleted} 条预测数据")
                return True
                
        except Exception as e:
            logger.error(f"清理数据失败: {e}")
            return False
    
    def vacuum_database(self) -> bool:
        """压缩数据库"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("VACUUM")
                logger.info("数据库压缩完成")
                return True
                
        except Exception as e:
            logger.error(f"数据库压缩失败: {e}")
            return False 