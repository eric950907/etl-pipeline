"""PDF 读取模块"""
import pdfplumber
from pathlib import Path
from typing import List, Dict, Any
from dataclasses import dataclass

@dataclass
class PDFProfile:
    file_path: str
    num_pages: int
    tables: List[Dict[str, Any]]
    text_preview: str

class PDFReader:
    """PDF 文件读取器"""
    
    @classmethod
    def profile(cls, file_path: str) -> PDFProfile:
        """分析 PDF 文件"""
        tables = []
        text_parts = []
        
        with pdfplumber.open(file_path) as pdf:
            num_pages = len(pdf.pages)
            
            # 提取文本（前3页）
            for page in pdf.pages[:3]:
                text = page.extract_text()
                if text:
                    text_parts.append(text[:500])
                
                # 尝试提取表格
                page_tables = page.extract_tables()
                if page_tables:
                    for table in page_tables:
                        tables.append({
                            'page': page.page_number,
                            'rows': len(table),
                            'cols': len(table[0]) if table else 0,
                            'data': table[:10]  # 前10行
                        })
        
        return PDFProfile(
            file_path=file_path,
            num_pages=num_pages,
            tables=tables,
            text_preview="\n".join(text_parts)
        )
