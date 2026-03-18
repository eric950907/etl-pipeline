"""Parquet 写入模块"""
import pandas as pd
from pathlib import Path
from typing import Optional

class ParquetWriter:
    """Parquet 文件写入器"""
    
    @classmethod
    def write(
        cls,
        df: pd.DataFrame,
        output_path: str,
        compression: str = "snappy"
    ) -> str:
        """写入 Parquet 文件"""
        # 确保目录存在
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        
        df.to_parquet(output_path, compression=compression, index=False)
        return output_path
    
    @classmethod
    def read(cls, file_path: str) -> pd.DataFrame:
        """读取 Parquet 文件"""
        return pd.read_parquet(file_path)
