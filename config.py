
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# PostgreSQL database connection details
# 优先使用环境变量，否则使用默认值
DB_CONFIG = {
    'host': os.environ.get('DB_HOST', 'localhost'),
    'database': os.environ.get('DB_NAME', 'raindict'),
    'user': os.environ.get('DB_USER', 'postgres'),
    'password': os.environ.get('DB_PASSWORD', '269260'),
    'port': os.environ.get('DB_PORT', '5432')
}