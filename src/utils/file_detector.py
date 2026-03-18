"""文件类型检测"""
from pathlib import Path
from typing import Literal
from dataclasses import dataclass

FileType = Literal["excel", "word", "pdf", "csv", "json", "xml", "text", "image", "unknown"]

@dataclass
class FileInfo:
    path: str
    name: str
    extension: str
    file_type: FileType
    size: int

class FileDetector:
    """文件类型检测器"""
    
    TYPE_MAP = {
        '.xlsx': 'excel',
        '.xls': 'excel',
        '.xlsm': 'excel',
        '.docx': 'word',
        '.doc': 'word',
        '.pdf': 'pdf',
        '.csv': 'csv',
        '.json': 'json',
        '.xml': 'xml',
        '.txt': 'text',
        '.log': 'text',
        '.png': 'image',
        '.jpg': 'image',
        '.jpeg': 'image',
        '.gif': 'image',
        '.bmp': 'image',
    }
    
    @classmethod
    def detect(cls, file_path: str) -> FileInfo:
        """检测文件类型"""
        p = Path(file_path)
        ext = p.suffix.lower()
        
        return FileInfo(
            path=str(p.absolute()),
            name=p.name,
            extension=ext,
            file_type=cls.TYPE_MAP.get(ext, 'unknown'),
            size=p.stat().st_size if p.exists() else 0
        )
    
    @classmethod
    def is_supported(cls, file_path: str) -> bool:
        """检查是否支持该文件类型"""
        info = cls.detect(file_path)
        return info.file_type != 'unknown'
