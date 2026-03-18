"""Profiler Agent - 文件扫描与元数据提取"""
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
import json
from datetime import datetime

from ..utils.file_detector import FileDetector, FileInfo
from ..utils.excel_reader import ExcelReader
from ..utils.pdf_reader import PDFReader
from ..utils.word_reader import WordReader


class ProfilerAgent:
    """
    Agent 1: Profiler
    扫描输入目录，提取所有文件的元数据
    """
    
    SUPPORTED_TYPES = ['excel', 'word', 'pdf', 'csv', 'json', 'text', 'image']
    
    def __init__(self):
        self.results: Dict[str, Any] = {}
    
    def scan_directory(self, input_dir: str) -> List[Dict[str, Any]]:
        """扫描目录下的所有支持的文件"""
        results = []
        input_path = Path(input_dir)
        
        if not input_path.exists():
            raise FileNotFoundError(f"Input directory not found: {input_dir}")
        
        for file_path in input_path.rglob('*'):
            if file_path.is_file():
                try:
                    info = FileDetector.detect(str(file_path))
                    if info.file_type in self.SUPPORTED_TYPES:
                        profile = self.profile_file(str(file_path))
                        results.append(profile)
                except Exception as e:
                    print(f"Error profiling {file_path}: {e}")
        
        return results
    
    def profile_file(self, file_path: str) -> Dict[str, Any]:
        """分析单个文件"""
        info = FileDetector.detect(file_path)
        
        profile = {
            'file_id': self._generate_id(file_path),
            'file_path': file_path,
            'file_name': info.name,
            'file_type': info.file_type,
            'size': info.size,
            'profile': None,
            'error': None,
            'profiled_at': datetime.now().isoformat()
        }
        
        try:
            if info.file_type == 'excel':
                profile['profile'] = self._profile_excel(file_path)
            elif info.file_type == 'pdf':
                profile['profile'] = self._profile_pdf(file_path)
            elif info.file_type == 'word':
                profile['profile'] = self._profile_word(file_path)
            elif info.file_type in ['csv', 'json', 'text']:
                profile['profile'] = self._profile_text_like(file_path)
            else:
                profile['error'] = f"Unsupported file type: {info.file_type}"
        except Exception as e:
            profile['error'] = str(e)
        
        return profile
    
    def _profile_excel(self, file_path: str) -> Dict[str, Any]:
        """分析 Excel 文件"""
        reader = ExcelReader()
        sheets = reader.get_sheets(file_path)
        
        # 取第一个 sheet 进行分析
        first_sheet = sheets[0] if sheets else None
        if first_sheet:
            excel_profile = reader.profile(file_path, first_sheet)
            return {
                'sheets': sheets,
                'primary_sheet': first_sheet,
                'columns': [
                    {
                        'name': col.name,
                        'type': col.inferred_type,
                        'null_count': col.null_count,
                        'null_ratio': col.null_ratio,
                        'sample': col.sample_values
                    }
                    for col in excel_profile.columns
                ],
                'total_rows': excel_profile.total_rows
            }
        return {'sheets': sheets}
    
    def _profile_pdf(self, file_path: str) -> Dict[str, Any]:
        """分析 PDF 文件"""
        reader = PDFReader()
        pdf_profile = reader.profile(file_path)
        return {
            'num_pages': pdf_profile.num_pages,
            'tables': pdf_profile.tables,
            'text_preview': pdf_profile.text_preview[:500]
        }
    
    def _profile_word(self, file_path: str) -> Dict[str, Any]:
        """分析 Word 文件"""
        reader = WordReader()
        word_profile = reader.profile(file_path)
        return {
            'paragraphs': word_profile.paragraphs,
            'tables': word_profile.tables,
            'text_preview': word_profile.text_preview[:500]
        }
    
    def _profile_text_like(self, file_path: str) -> Dict[str, Any]:
        """分析 CSV/JSON/Text 文件"""
        import pandas as pd
        
        ext = Path(file_path).suffix.lower()
        
        if ext == '.csv':
            df = pd.read_csv(file_path, nrows=100)
        elif ext == '.json':
            df = pd.read_json(file_path, nrows=100)
        else:
            # 文本文件
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read(1000)
            return {'type': 'text', 'preview': content}
        
        return {
            'columns': list(df.columns),
            'dtypes': {c: str(d) for c, d in df.dtypes.items()},
            'shape': df.shape,
            'preview': df.head(5).to_dict('records')
        }
    
    @staticmethod
    def _generate_id(file_path: str) -> str:
        """生成文件唯一 ID"""
        import hashlib
        return hashlib.md5(file_path.encode()).hexdigest()[:12]
    
    def save_profiles(self, profiles: List[Dict[str, Any]], output_path: str) -> None:
        """保存 profiles 到 JSON 文件"""
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(profiles, f, indent=2, ensure_ascii=False)
    
    def load_profiles(self, input_path: str) -> List[Dict[str, Any]]:
        """从 JSON 文件加载 profiles"""
        with open(input_path, 'r', encoding='utf-8') as f:
            return json.load(f)
