import os

# 应用程序配置
APP_NAME = "个人财务管理工具"
APP_VERSION = "1.0.0"

# 数据库配置
DATABASE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
DATABASE_NAME = "finance.db"
DATABASE_PATH = os.path.join(DATABASE_DIR, DATABASE_NAME)

# 加密配置
KEY_FILE = os.path.join(DATABASE_DIR, "encryption.key")

# 确保数据目录存在
if not os.path.exists(DATABASE_DIR):
    os.makedirs(DATABASE_DIR)
