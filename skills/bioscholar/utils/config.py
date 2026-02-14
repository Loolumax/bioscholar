"""
全局配置文件
"""
import os
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent.parent

# 数据目录
DATA_DIR = PROJECT_ROOT / "data"
PAPERS_DIR = DATA_DIR / "papers"
METHODS_DIR = DATA_DIR / "methods"
TEMPLATES_DIR = DATA_DIR / "templates"

# 知识库目录
KNOWLEDGE_BASE_DIR = PROJECT_ROOT / "knowledge-base"
VECTOR_DB_DIR = KNOWLEDGE_BASE_DIR / "vector_db"
CACHE_DIR = KNOWLEDGE_BASE_DIR / "cache"

# 日志目录
LOGS_DIR = PROJECT_ROOT / "logs"

# 创建所有必要的目录
for dir_path in [DATA_DIR, PAPERS_DIR, METHODS_DIR, TEMPLATES_DIR,
                 KNOWLEDGE_BASE_DIR, VECTOR_DB_DIR, CACHE_DIR, LOGS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# LLM配置
LLM_CONFIG = {
    "provider": "anthropic",
    "model": os.getenv("ANTHROPIC_MODEL", "glm-4.7"),  # GLM-4.7 或 Claude 模型
    "api_key": os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN"),
    "base_url": os.getenv("ANTHROPIC_BASE_URL"),  # GLM: https://open.bigmodel.cn/api/anthropic
    "max_tokens": 8192,
    "temperature": 0.3,
}

# 向量数据库配置
VECTOR_DB_CONFIG = {
    "type": "chromadb",
    "path": str(VECTOR_DB_DIR),
    "collection_name": "bioscholar_knowledge",
    "embedding_model": "text-embedding-ada-002",  # 如果使用OpenAI
}

# 文献解析配置
PARSER_CONFIG = {
    "supported_formats": [".pdf", ".html", ".htm"],
    "max_pdf_size": 50 * 1024 * 1024,  # 50MB
    "arxiv_download_format": "pdf",
}

# 方法比较配置
METHOD_COMPARATOR_CONFIG = {
    "extraction_categories": {
        "protein_purification": [
            "resin_type", "column_volume", "equilibration_volume",
            "buffer_tris_conc", "buffer_ph", "nacl_conc", "imidazole_conc",
            "flow_rate", "temperature", "elution_volume"
        ],
        "chromatography": [
            "column_type", "resin_type", "column_volume",
            "buffer_composition", "ph", "gradient_type",
            "flow_rate", "detection_method"
        ],
        "crystallization": [
            "protein_conc", "precipitant_type", "precipitant_conc",
            "ph", "temperature", "method", "additives"
        ]
    },
    "default_category": "protein_purification",
}

# 日志配置
LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {
            "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        },
    },
    "handlers": {
        "file": {
            "class": "logging.FileHandler",
            "filename": str(LOGS_DIR / "bioscholar.log"),
            "formatter": "standard",
            "level": "INFO",
        },
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "standard",
            "level": "INFO",
        },
    },
    "loggers": {
        "bioscholar": {
            "handlers": ["file", "console"],
            "level": "INFO",
            "propagate": False,
        },
    },
}
