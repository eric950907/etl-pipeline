"""Word 读取模块"""
from docx import Document
from pathlib import Path
from typing import List, Dict, Any
from dataclasses import dataclass

@dataclass
class WordProfile:
    file_path: str
    paragraphs: int
    tables: List[Dict[str, Any]]
    text_preview: str

class WordReader:
    """Word 文件读取器"""
    
    @classmethod
    def profile(cls, file_path: str) -> WordProfile:
        """分析 Word 文件"""
        doc = Document(file_path)
        
        # 段落统计
        paragraphs = len(doc.paragraphs)
        
        # 表格提取
        tables = []
        for i, table in enumerate(doc.tables):
            rows = len(table.rows)
            cols = len(table.columns) if table.rows else 0
            tables.append({
                'table_id': i,
                'rows': rows,
                'cols': cols
            })
        
        # 文本预览
        text_parts = [p.text[:200] for p in doc.paragraphs[:10] if p.text.strip()]
        
        return WordProfile(
            file_path=file_path,
            paragraphs=paragraphs,
            tables=tables,
            text_preview="\n".join(text_parts)
        )
