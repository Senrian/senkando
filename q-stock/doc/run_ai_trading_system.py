#!/usr/bin/env python3.11
# -*- coding: utf-8 -*-
"""
AI股票交易系统启动器
检查依赖并启动系统
"""

import sys
import subprocess
import os
from pathlib import Path

def check_dependencies():
    """检查依赖包"""
    required_packages = [
        ('PySide6', 'GUI框架'),
        ('numpy', '数值计算'),
        ('pandas', '数据处理'),
        ('polars', '高性能数据处理'),
        ('scikit-learn', '机器学习'),
        ('torch', '深度学习'),
        ('pyqtgraph', '图表绘制'),
        ('requests', 'HTTP请求'),
    ]
    
    missing_packages = []
    
    print("🔍 检查依赖包...")
    for package, description in required_packages:
        try:
            __import__(package)
            print(f"✅ {package:<15} - {description}")
        except ImportError:
            print(f"❌ {package:<15} - {description} (缺失)")
            missing_packages.append(package)
    
    return missing_packages

def install_missing_packages(packages):
    """安装缺失的包"""
    if not packages:
        return True
    
    print(f"\n📦 发现 {len(packages)} 个缺失的包，正在安装...")
    
    for package in packages:
        print(f"正在安装 {package}...")
        try:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', package])
            print(f"✅ {package} 安装成功")
        except subprocess.CalledProcessError:
            print(f"❌ {package} 安装失败")
            return False
    
    return True

def check_python_version():
    """检查Python版本"""
    version = sys.version_info
    print(f"🐍 Python版本: {version.major}.{version.minor}.{version.micro}")
    
    if version.major == 3 and version.minor >= 10:
        print("✅ Python版本符合要求 (3.10+)")
        return True
    else:
        print("❌ Python版本过低，建议使用Python 3.10+")
        return False

def main():
    """主函数"""
    print("=" * 60)
    print("🚀 AI驱动股票预测与量化交易系统")
    print("=" * 60)
    
    # 检查Python版本
    if not check_python_version():
        print("\n⚠️ 建议升级Python版本后再运行")
        input("按回车键继续...")
    
    # 检查依赖
    missing = check_dependencies()
    
    # 安装缺失的包
    if missing:
        install_choice = input(f"\n是否自动安装缺失的包? (y/n): ").lower().strip()
        if install_choice == 'y':
            if not install_missing_packages(missing):
                print("❌ 部分包安装失败，系统可能无法正常运行")
                input("按回车键继续...")
        else:
            print("⚠️ 未安装缺失的包，系统可能无法正常运行")
            input("按回车键继续...")
    
    # 启动系统
    print("\n🎯 启动AI股票交易系统...")
    
    try:
        # 获取系统文件路径
        current_dir = Path(__file__).parent
        system_file = current_dir / "examples" / "advanced" / "ai_stock_trading_system.py"
        
        if system_file.exists():
            print(f"✅ 找到系统文件: {system_file}")
            
            # 启动系统
            subprocess.run([sys.executable, str(system_file)])
        else:
            print(f"❌ 找不到系统文件: {system_file}")
            print("请确保文件存在")
    
    except KeyboardInterrupt:
        print("\n👋 系统被用户中断")
    except Exception as e:
        print(f"\n❌ 启动失败: {e}")
        input("按回车键退出...")

if __name__ == "__main__":
    main() 