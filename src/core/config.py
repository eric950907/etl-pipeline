"""配置管理模块"""
import os
from pathlib import Path
from typing import Optional
import yaml
from dataclasses import dataclass, field

@dataclass
class ETLConfig:
    """ETL 配置"""
    input_dir: str = "./data/inputs"
    output_dir: str = "./data/outputs"
    templates_dir: str = "./templates"
    db_path: str = "./etl_state.db"
    
    # LLM 配置
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4"
    
    # 执行配置
    max_retries: int = 3
    sandbox_enabled: bool = True
    
    @classmethod
    def from_yaml(cls, path: str) -> "ETLConfig":
        """从 YAML 加载配置"""
        if os.path.exists(path):
            with open(path) as f:
                data = yaml.safe_load(f)
                return cls(**data)
        return cls()
    
    def to_yaml(self, path: str):
        """保存配置到 YAML"""
        with open(path, 'w') as f:
            yaml.dump(self.__dict__, f)

# 全局配置实例
config = ETLConfig()
