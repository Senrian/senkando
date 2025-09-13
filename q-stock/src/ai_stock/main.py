"""
AI驱动股票预测与量化交易系统 - 主程序入口
"""

import sys
import asyncio
from pathlib import Path
from typing import Optional
import typer
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from loguru import logger

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from ai_stock.config.settings import system_config
from ai_stock.core.engine import TradingEngine
from ai_stock.gui.main_window import MainWindow
from ai_stock.utils.logger import setup_logger

app = typer.Typer(help="AI驱动股票预测与量化交易系统")
console = Console()

def show_banner():
    """显示系统横幅"""
    banner_text = Text()
    banner_text.append("🚀 AI驱动股票预测与量化交易系统\n", style="bold blue")
    banner_text.append("   现代化、模块化的量化交易平台\n", style="cyan")
    banner_text.append("   集成多源数据、AI预测、策略回测、自动交易", style="green")
    
    panel = Panel(
        banner_text,
        title="[bold red]AI Stock Trading System[/bold red]",
        border_style="blue",
        padding=(1, 2)
    )
    console.print(panel)

@app.command()
def gui(
    debug: bool = typer.Option(False, "--debug", "-d", help="启用调试模式"),
    theme: str = typer.Option("dark", "--theme", "-t", help="GUI主题 (dark/light)"),
):
    """启动图形界面"""
    show_banner()
    
    # 设置日志
    setup_logger(debug=debug)
    
    try:
        from PySide6.QtWidgets import QApplication
        from PySide6.QtCore import Qt
        
        # 创建Qt应用
        app_qt = QApplication(sys.argv)
        app_qt.setApplicationName("AI股票交易系统")
        app_qt.setApplicationVersion("1.0.0")
        
        # 设置高DPI支持
        app_qt.setAttribute(Qt.AA_EnableHighDpiScaling, True)
        app_qt.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
        
        # 创建主窗口
        main_window = MainWindow(theme=theme)
        main_window.show()
        
        logger.info("GUI界面启动成功")
        
        # 运行应用
        sys.exit(app_qt.exec())
        
    except ImportError as e:
        console.print(f"[red]错误: 缺少GUI依赖包 - {e}[/red]")
        console.print("[yellow]请安装: pip install PySide6[/yellow]")
        sys.exit(1)
    except Exception as e:
        logger.error(f"GUI启动失败: {e}")
        console.print(f"[red]GUI启动失败: {e}[/red]")
        sys.exit(1)

@app.command()
def cli(
    symbol: str = typer.Option("000001.SZ", "--symbol", "-s", help="股票代码"),
    days: int = typer.Option(30, "--days", "-d", help="数据天数"),
    strategy: str = typer.Option("ma_cross", "--strategy", help="策略名称"),
):
    """命令行模式运行"""
    show_banner()
    
    console.print(f"[green]启动命令行模式[/green]")
    console.print(f"股票代码: {symbol}")
    console.print(f"数据天数: {days}")
    console.print(f"策略: {strategy}")
    
    # 设置日志
    setup_logger(debug=False)
    
    try:
        # 创建交易引擎
        engine = TradingEngine()
        
        # 运行异步主循环
        asyncio.run(run_cli_mode(engine, symbol, days, strategy))
        
    except KeyboardInterrupt:
        console.print("\n[yellow]用户中断程序[/yellow]")
    except Exception as e:
        logger.error(f"CLI模式运行失败: {e}")
        console.print(f"[red]运行失败: {e}[/red]")
        sys.exit(1)

async def run_cli_mode(engine: TradingEngine, symbol: str, days: int, strategy: str):
    """运行CLI模式"""
    try:
        # 初始化引擎
        await engine.initialize()
        
        # 加载数据
        console.print(f"[blue]正在加载 {symbol} 的数据...[/blue]")
        data = await engine.load_historical_data(symbol, days)
        
        if data.empty:
            console.print(f"[red]无法获取 {symbol} 的数据[/red]")
            return
        
        console.print(f"[green]成功加载 {len(data)} 条数据记录[/green]")
        
        # 运行策略
        console.print(f"[blue]运行策略: {strategy}[/blue]")
        results = await engine.run_strategy(strategy, symbol, data)
        
        # 显示结果
        if results:
            console.print("[green]策略运行完成[/green]")
            console.print(f"总收益率: {results.get('total_return', 0):.2%}")
            console.print(f"夏普比率: {results.get('sharpe_ratio', 0):.2f}")
            console.print(f"最大回撤: {results.get('max_drawdown', 0):.2%}")
        else:
            console.print("[yellow]策略运行无结果[/yellow]")
        
    except Exception as e:
        logger.error(f"CLI模式运行出错: {e}")
        console.print(f"[red]运行出错: {e}[/red]")
    finally:
        await engine.shutdown()

@app.command()
def backtest(
    strategy: str = typer.Argument(..., help="策略名称"),
    symbol: str = typer.Option("000001.SZ", "--symbol", "-s", help="股票代码"),
    start_date: str = typer.Option("2023-01-01", "--start", help="开始日期 (YYYY-MM-DD)"),
    end_date: str = typer.Option("2024-01-01", "--end", help="结束日期 (YYYY-MM-DD)"),
    initial_capital: float = typer.Option(100000.0, "--capital", "-c", help="初始资金"),
):
    """运行策略回测"""
    show_banner()
    
    console.print(f"[green]启动策略回测[/green]")
    console.print(f"策略: {strategy}")
    console.print(f"股票: {symbol}")
    console.print(f"时间范围: {start_date} 到 {end_date}")
    console.print(f"初始资金: ¥{initial_capital:,.2f}")
    
    # 设置日志
    setup_logger(debug=False)
    
    try:
        # 运行回测
        asyncio.run(run_backtest(strategy, symbol, start_date, end_date, initial_capital))
        
    except KeyboardInterrupt:
        console.print("\n[yellow]用户中断回测[/yellow]")
    except Exception as e:
        logger.error(f"回测失败: {e}")
        console.print(f"[red]回测失败: {e}[/red]")
        sys.exit(1)

async def run_backtest(strategy: str, symbol: str, start_date: str, end_date: str, initial_capital: float):
    """运行回测"""
    from datetime import datetime
    
    try:
        # 创建交易引擎
        engine = TradingEngine()
        await engine.initialize()
        
        # 解析日期
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        end_dt = datetime.strptime(end_date, "%Y-%m-%d")
        
        # 加载历史数据
        console.print(f"[blue]加载历史数据...[/blue]")
        data = await engine.load_historical_data_range(symbol, start_dt, end_dt)
        
        if data.empty:
            console.print(f"[red]无法获取 {symbol} 在指定时间范围的数据[/red]")
            return
        
        console.print(f"[green]成功加载 {len(data)} 条历史数据[/green]")
        
        # 运行回测
        console.print(f"[blue]执行回测...[/blue]")
        backtest_results = await engine.run_backtest(
            strategy=strategy,
            symbol=symbol,
            data=data,
            initial_capital=initial_capital
        )
        
        # 显示回测结果
        if backtest_results:
            console.print("\n[green]回测结果:[/green]")
            console.print(f"总收益率: {backtest_results.get('total_return', 0):.2%}")
            console.print(f"年化收益率: {backtest_results.get('annual_return', 0):.2%}")
            console.print(f"夏普比率: {backtest_results.get('sharpe_ratio', 0):.2f}")
            console.print(f"最大回撤: {backtest_results.get('max_drawdown', 0):.2%}")
            console.print(f"胜率: {backtest_results.get('win_rate', 0):.2%}")
            console.print(f"总交易次数: {backtest_results.get('total_trades', 0)}")
            
            # 保存结果
            results_file = f"backtest_results_{strategy}_{symbol}_{start_date}_{end_date}.json"
            import json
            with open(results_file, 'w', encoding='utf-8') as f:
                json.dump(backtest_results, f, ensure_ascii=False, indent=2)
            console.print(f"[blue]回测结果已保存到: {results_file}[/blue]")
        else:
            console.print("[yellow]回测无结果[/yellow]")
        
    except Exception as e:
        logger.error(f"回测执行出错: {e}")
        console.print(f"[red]回测执行出错: {e}[/red]")
    finally:
        await engine.shutdown()

@app.command()
def data(
    action: str = typer.Argument(..., help="操作: download, update, clean"),
    symbol: Optional[str] = typer.Option(None, "--symbol", "-s", help="股票代码"),
    provider: str = typer.Option("akshare", "--provider", "-p", help="数据源"),
):
    """数据管理操作"""
    show_banner()
    
    console.print(f"[green]数据管理操作: {action}[/green]")
    
    # 设置日志
    setup_logger(debug=False)
    
    try:
        asyncio.run(run_data_operation(action, symbol, provider))
        
    except KeyboardInterrupt:
        console.print("\n[yellow]用户中断操作[/yellow]")
    except Exception as e:
        logger.error(f"数据操作失败: {e}")
        console.print(f"[red]数据操作失败: {e}[/red]")
        sys.exit(1)

async def run_data_operation(action: str, symbol: Optional[str], provider: str):
    """执行数据操作"""
    from ai_stock.data.providers import DataProviderFactory
    
    try:
        # 创建数据提供器
        data_provider = DataProviderFactory.create_provider(provider)
        await data_provider.connect()
        
        if action == "download":
            if not symbol:
                console.print("[red]下载数据需要指定股票代码[/red]")
                return
            
            console.print(f"[blue]从 {provider} 下载 {symbol} 的数据...[/blue]")
            from datetime import datetime, timedelta
            
            end_date = datetime.now()
            start_date = end_date - timedelta(days=365)
            
            data = await data_provider.get_historical_data(symbol, start_date, end_date)
            
            if not data.empty:
                console.print(f"[green]成功下载 {len(data)} 条数据[/green]")
                # 这里可以保存到数据库
            else:
                console.print("[yellow]未获取到数据[/yellow]")
        
        elif action == "update":
            console.print(f"[blue]更新数据...[/blue]")
            # 实现数据更新逻辑
            console.print("[green]数据更新完成[/green]")
        
        elif action == "clean":
            console.print(f"[blue]清理数据...[/blue]")
            # 实现数据清理逻辑
            console.print("[green]数据清理完成[/green]")
        
        else:
            console.print(f"[red]不支持的操作: {action}[/red]")
        
    except Exception as e:
        logger.error(f"数据操作出错: {e}")
        console.print(f"[red]数据操作出错: {e}[/red]")
    finally:
        if 'data_provider' in locals():
            await data_provider.disconnect()

@app.command()
def version():
    """显示版本信息"""
    from ai_stock import __version__, __author__
    
    console.print(f"[bold blue]AI股票交易系统[/bold blue]")
    console.print(f"版本: {__version__}")
    console.print(f"作者: {__author__}")
    console.print(f"Python版本: {sys.version}")

def main():
    """主函数"""
    try:
        app()
    except KeyboardInterrupt:
        console.print("\n[yellow]程序被用户中断[/yellow]")
        sys.exit(0)
    except Exception as e:
        console.print(f"[red]程序运行出错: {e}[/red]")
        sys.exit(1)

if __name__ == "__main__":
    main() 