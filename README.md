# 心理测试Web应用

一个完整的心理测试平台，使用Python Flask和MySQL构建。

## 功能特点

- 多种类型的心理测试（单选、量表等）
- 自动评分和结果分析
- 美观的用户界面
- 管理员面板
- 测试统计和分析
- 响应式设计

## 快速开始

### 1. 环境要求

- Python 3.8+
- MySQL 5.7+
- pip (Python包管理器)

### 2. 安装步骤

```bash
# 1. 克隆项目
git clone <repository-url>
cd psychological-test-app

# 2. 创建虚拟环境
python -m venv venv

# 3. 激活虚拟环境
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 4. 安装依赖
pip install -r requirements.txt

# 5. 配置环境变量
# 复制.env.example为.env并修改数据库配置
cp .env.example .env

# 6. 初始化数据库
mysql -u root -p < database/schema.sql
mysql -u root -p < database/sample_data.sql

# 7. 运行应用
python app.py