#!/usr/bin/env python3
"""
AI驱动股票预测与量化交易系统 - 快速启动脚本
"""

import sys
import os
from pathlib import Path

# 添加src目录到Python路径
project_root = Path(__file__).parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))

def check_dependencies():
    """检查依赖包"""
    required_packages = {
        'pandas': '数据处理',
        'numpy': '数值计算', 
        'PySide6': 'GUI框架',
        'loguru': '日志系统',
        'pydantic': '配置管理',
        'rich': '终端美化',
        'typer': '命令行工具'
    }
    
    missing_packages = []
    
    for package, description in required_packages.items():
        try:
            __import__(package)
            print(f"✅ {package:<12} - {description}")
        except ImportError:
            print(f"❌ {package:<12} - {description} (缺失)")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n⚠️  缺少 {len(missing_packages)} 个依赖包")
        print("请运行以下命令安装:")
        print(f"pip install {' '.join(missing_packages)}")
        return False
    
    print(f"\n🎉 所有依赖包检查通过!")
    return True

def main():
    """主函数"""
    print("=" * 60)
    print("🚀 AI驱动股票预测与量化交易系统")
    print("=" * 60)
    
    # 检查Python版本
    if sys.version_info < (3, 10):
        print(f"❌ Python版本过低: {sys.version}")
        print("请使用Python 3.10或更高版本")
        return
    
    print(f"🐍 Python版本: {sys.version.split()[0]} ✅")
    
    # 检查依赖
    print("\n🔍 检查依赖包...")
    if not check_dependencies():
        return
    
    # 创建必要目录
    dirs_to_create = ['data', 'logs', 'config']
    for dir_name in dirs_to_create:
        dir_path = project_root / dir_name
        dir_path.mkdir(exist_ok=True)
    
    print("\n📁 项目目录结构已准备就绪")
    
    # 显示启动选项
    print("\n" + "=" * 60)
    print("请选择启动模式:")
    print("1. 🖥️  GUI模式 (图形界面)")
    print("2. 💻 CLI模式 (命令行)")
    print("3. 📊 回测模式")
    print("4. 📈 数据管理")
    print("5. ❓ 帮助信息")
    print("0. 🚪 退出")
    print("=" * 60)
    
    while True:
        try:
            choice = input("\n请输入选择 (0-5): ").strip()
            
            if choice == "0":
                print("👋 再见!")
                break
            elif choice == "1":
                launch_gui()
                break
            elif choice == "2":
                launch_cli()
                break
            elif choice == "3":
                launch_backtest()
                break
            elif choice == "4":
                launch_data_manager()
                break
            elif choice == "5":
                show_help()
            else:
                print("❌ 无效选择，请输入0-5之间的数字")
        except KeyboardInterrupt:
            print("\n👋 再见!")
            break
        except Exception as e:
            print(f"❌ 出错: {e}")

def launch_gui():
    """启动GUI模式"""
    print("\n🖥️  启动GUI模式...")
    try:
        from ai_stock.main import main as main_app
        sys.argv = ["ai-stock", "gui"]
        main_app()
    except ImportError as e:
        print(f"❌ GUI启动失败: {e}")
        print("请确保已安装PySide6: pip install PySide6")
    except Exception as e:
        print(f"❌ GUI启动出错: {e}")

def launch_cli():
    """启动CLI模式"""
    print("\n💻 启动CLI模式...")
    
    symbol = input("请输入股票代码 (默认: 000001.SZ): ").strip() or "000001.SZ"
    days = input("请输入数据天数 (默认: 30): ").strip() or "30"
    
    try:
        from ai_stock.main import main as main_app
        sys.argv = ["ai-stock", "cli", "--symbol", symbol, "--days", days]
        main_app()
    except Exception as e:
        print(f"❌ CLI启动出错: {e}")

def launch_backtest():
    """启动回测模式"""
    print("\n📊 启动回测模式...")
    
    strategy = input("请输入策略名称 (默认: ma_cross): ").strip() or "ma_cross"
    symbol = input("请输入股票代码 (默认: 000001.SZ): ").strip() or "000001.SZ"
    start_date = input("请输入开始日期 (默认: 2023-01-01): ").strip() or "2023-01-01"
    end_date = input("请输入结束日期 (默认: 2024-01-01): ").strip() or "2024-01-01"
    
    try:
        from ai_stock.main import main as main_app
        sys.argv = ["ai-stock", "backtest", strategy, "--symbol", symbol, 
                   "--start", start_date, "--end", end_date]
        main_app()
    except Exception as e:
        print(f"❌ 回测启动出错: {e}")

def launch_data_manager():
    """启动数据管理"""
    print("\n📈 数据管理模式...")
    
    print("数据操作:")
    print("1. download - 下载数据")
    print("2. update - 更新数据") 
    print("3. clean - 清理数据")
    
    action = input("请选择操作: ").strip()
    if action not in ["download", "update", "clean"]:
        print("❌ 无效操作")
        return
    
    symbol = None
    if action == "download":
        symbol = input("请输入股票代码: ").strip()
        if not symbol:
            print("❌ 下载数据需要股票代码")
            return
    
    try:
        from ai_stock.main import main as main_app
        if symbol:
            sys.argv = ["ai-stock", "data", action, "--symbol", symbol]
        else:
            sys.argv = ["ai-stock", "data", action]
        main_app()
    except Exception as e:
        print(f"❌ 数据管理出错: {e}")

def show_help():
    """显示帮助信息"""
    print("\n" + "=" * 60)
    print("📖 AI股票交易系统帮助")
    print("=" * 60)
    print("""
🎯 系统功能:
  • 多源数据获取 (Tushare, AkShare, Yahoo Finance)
  • AI模型预测 (随机森林, XGBoost, LSTM)
  • 技术指标计算 (MA, MACD, RSI, 布林带等)
  • 量化策略回测
  • 风险控制监控
  • 图形化界面

🚀 快速开始:
  1. 选择GUI模式体验完整功能
  2. 使用CLI模式进行命令行操作
  3. 运行回测验证策略效果

📁 项目结构:
  • src/ai_stock/ - 核心代码
  • data/ - 数据存储
  • logs/ - 日志文件
  • config/ - 配置文件

🔧 配置文件:
  • 复制 .env.example 为 .env
  • 配置数据源API密钥
  • 调整系统参数

📞 技术支持:
  • 查看文档: docs/
  • 问题反馈: GitHub Issues
    """)

if __name__ == "__main__":
    main() 