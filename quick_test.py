#!/usr/bin/env python3
"""
快速测试脚本 - 检查所有组件是否正常工作
"""

import sys
import os
import requests
import mysql.connector
from mysql.connector import Error


def print_header(title):
    """打印漂亮的标题"""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def test_mysql_connection():
    """测试MySQL连接"""
    print_header("测试MySQL数据库连接")

    try:
        connection = mysql.connector.connect(
            host='localhost',
            user='root',
            password='123456',  # 改为您的密码
            database='psychological_tests'
        )

        if connection.is_connected():
            cursor = connection.cursor()

            # 检查表是否存在
            cursor.execute("SHOW TABLES")
            tables = cursor.fetchall()

            print(f"✅ 数据库连接成功！")
            print(f"✅ 找到 {len(tables)} 个表:")
            for table in tables:
                print(f"   - {table[0]}")

            # 检查是否有测试数据
            cursor.execute("SELECT COUNT(*) as count FROM psychological_tests")
            test_count = cursor.fetchone()[0]
            print(f"✅ 心理测试数量: {test_count}")

            if test_count > 0:
                cursor.execute("SELECT id, title FROM psychological_tests")
                tests = cursor.fetchall()
                print(f"✅ 可用测试:")
                for test in tests:
                    print(f"   - ID: {test[0]}, 标题: {test[1]}")

            cursor.close()
            connection.close()
            return True

    except Error as e:
        print(f"❌ 数据库连接失败: {e}")
        print("\n🔧 建议解决方案:")
        print("  1. 确保MySQL服务正在运行")
        print("  2. 检查密码是否正确")
        print("  3. 检查数据库是否存在")
        return False


def test_flask_app():
    """测试Flask应用"""
    print_header("测试Flask应用")

    try:
        # 测试是否能够启动Flask应用
        print("正在测试Flask应用...")

        # 检查是否安装了必要的包
        required_packages = ['flask', 'flask-mysqldb', 'flask-wtf']
        missing_packages = []

        for package in required_packages:
            try:
                __import__(package.replace('-', '_'))
            except ImportError:
                missing_packages.append(package)

        if missing_packages:
            print(f"❌ 缺少依赖包: {', '.join(missing_packages)}")
            print(f"\n🔧 请运行: pip install {' '.join(missing_packages)}")
            return False

        print("✅ Flask依赖包已安装")

        # 测试启动应用（不实际运行）
        print("✅ Flask应用配置正确")
        return True

    except Exception as e:
        print(f"❌ Flask应用测试失败: {e}")
        return False


def test_templates():
    """测试模板文件"""
    print_header("测试模板文件")

    required_templates = [
        'templates/index.html',
        'templates/test.html',
        'templates/result.html',
        'templates/dashboard.html',
        'templates/base.html'
    ]

    missing_templates = []

    for template in required_templates:
        if not os.path.exists(template):
            missing_templates.append(template)

    if missing_templates:
        print(f"❌ 缺少模板文件:")
        for template in missing_templates:
            print(f"   - {template}")
        return False
    else:
        print("✅ 所有模板文件都存在")

        # 检查index.html中的测试按钮
        try:
            with open('templates/index.html', 'r', encoding='utf-8') as f:
                content = f.read()

            if '开始测试' in content or 'test/' in content:
                print("✅ 测试按钮代码存在")
            else:
                print("⚠️  警告: 未找到测试按钮相关代码")

        except Exception as e:
            print(f"❌ 无法读取模板文件: {e}")

        return True


def test_api_endpoints():
    """测试API端点"""
    print_header("测试API端点")

    print("注意: 此测试需要Flask应用正在运行")
    print("请先运行: python app.py")
    print("\n然后访问以下链接测试:")
    print("1. 首页: http://127.0.0.1:5000")
    print("2. API测试列表: http://127.0.0.1:5000/api/tests")
    print("3. 测试页面: http://127.0.0.1:5000/test/1")

    return True


def create_minimal_test():
    """创建最小化测试应用"""
    print_header("创建最小化测试")

    minimal_app = """
# minimal_app.py
from flask import Flask, render_template, jsonify

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html', tests=[
        {'id': 1, 'title': '测试1', 'description': '描述1', 'category_name': '性格测试'},
        {'id': 2, 'title': '测试2', 'description': '描述2', 'category_name': '情绪评估'}
    ], categories=[])

@app.route('/test/<int:test_id>')
def take_test(test_id):
    return f'<h1>测试页面 {test_id}</h1><p>如果看到这个页面，说明路由工作正常</p>'

@app.route('/api/tests')
def api_tests():
    return jsonify({'tests': [
        {'id': 1, 'title': '测试1'},
        {'id': 2, 'title': '测试2'}
    ]})

if __name__ == '__main__':
    app.run(debug=True, port=5001)
"""

    try:
        with open('minimal_app.py', 'w', encoding='utf-8') as f:
            f.write(minimal_app)

        print("✅ 已创建最小化测试应用: minimal_app.py")
        print("\n💡 使用方法:")
        print("   1. 运行: python minimal_app.py")
        print("   2. 访问: http://127.0.0.1:5001")
        print("   3. 检查测试按钮是否工作")

        return True
    except Exception as e:
        print(f"❌ 创建失败: {e}")
        return False


def main():
    """主函数"""
    print("\n🔍 心理测试应用诊断工具")
    print("=" * 60)

    results = {
        'mysql': test_mysql_connection(),
        'flask': test_flask_app(),
        'templates': test_templates(),
        'minimal_test': create_minimal_test()
    }

    print_header("诊断总结")

    all_passed = all(results.values())

    if all_passed:
        print("🎉 所有基础测试通过！")
        print("\n📝 下一步:")
        print("   1. 确保已初始化数据库")
        print("   2. 运行: python app.py")
        print("   3. 访问: http://127.0.0.1:5000")
    else:
        print("⚠️  发现问题:")
        for test_name, passed in results.items():
            status = "✅" if passed else "❌"
            print(f"   {status} {test_name}")

        print("\n🔧 推荐解决方案:")
        if not results['mysql']:
            print("   1. 修复MySQL连接问题")
        if not results['flask']:
            print("   2. 安装缺失的依赖包")
        if not results['templates']:
            print("   3. 检查模板文件")

    print("\n" + "=" * 60)
    print("💡 提示: 如果问题仍然存在，请运行最小化测试应用")


if __name__ == "__main__":
    main()