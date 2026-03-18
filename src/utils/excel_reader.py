"""Excel 读取模块"""
import openpyxl
import pandas as pd
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

@dataclass
class ColumnProfile:
    name: str
    inferred_type: str
    null_count: int
    null_ratio: float
    sample_values: List[Any]
    row_count: int

@dataclass
class ExcelProfile:
    file_path: str
    sheets: List[str]
    columns: List[ColumnProfile]
    total_rows: int

class ExcelReader:
    """Excel 文件读取器"""
    
    @classmethod
    def get_sheets(cls, file_path: str) -> List[str]:
        """获取所有 sheet 名称"""
        wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
        sheets = wb.sheetnames
        wb.close()
        return sheets
    
    @classmethod
    def read_headers(cls, file_path: str, sheet_name: str, num_rows: int = 5) -> List[List[str]]:
        """读取前几行作为潜在 header"""
        wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
        ws = wb[sheet_name]
        
        headers = []
        for i, row in enumerate(ws.iter_rows(max_row=num_rows, values_only=True)):
            if i < num_rows:
                headers.append([str(v) if v is not None else "" for v in row])
        
        wb.close()
        return headers
    
    @classmethod
    def profile(cls, file_path: str, sheet_name: str = None) -> ExcelProfile:
        """分析 Excel 文件"""
        wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
        sheets = wb.sheetnames
        
        if not sheet_name:
            sheet_name = sheets[0]
        
        ws = wb[sheet_name]
        
        # 读取所有数据
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            wb.close()
            return ExcelProfile(file_path, sheets, [], 0)
        
        total_rows = len(rows)
        
        # 推断 header 行（通常在第 2-3 行）
        header_row = 1  # 默认第一行
        for i in range(min(3, len(rows))):
            if rows[i] and any(rows[i]):
                header_row = i
                break
        
        headers = rows[header_row]
        data_rows = rows[header_row + 1:]
        
        # 分析每列
        columns = []
        num_cols = len(headers) if headers else 0
        
        for col_idx in range(num_cols):
            col_name = headers[col_idx] if col_idx < len(headers) else f"Column_{col_idx}"
            col_values = [row[col_idx] for row in data_rows if col_idx < len(row)]
            
            # 计算空值
            non_null = [v for v in col_values if v is not None and str(v).strip()]
            null_count = len(col_values) - len(non_null)
            null_ratio = null_count / len(col_values) if col_values else 0
            
            # 推断类型
            inferred_type = cls._infer_type(non_null)
            
            columns.append(ColumnProfile(
                name=str(col_name),
                inferred_type=inferred_type,
                null_count=null_count,
                null_ratio=round(null_ratio, 3),
                sample_values=non_null[:5],
                row_count=total_rows
            ))
        
        wb.close()
        
        return ExcelProfile(
            file_path=file_path,
            sheets=sheets,
            columns=columns,
            total_rows=total_rows
        )
    
    @staticmethod
    def _infer_type(values: List[Any]) -> str:
        """推断列数据类型"""
        if not values:
            return "unknown"
        
        # 检查数值类型
        numeric_count = 0
        date_count = 0
        email_count = 0
        
        for v in values[:100]:  # 只检查前100个
            if isinstance(v, (int, float)):
                numeric_count += 1
            elif isinstance(v, str):
                v_lower = v.lower().strip()
                # 简单日期检测
                if any(x in v_lower for x in ['/', '-']) and any(c.isdigit() for c in v):
                    date_count += 1
                # 简单 email 检测
                if '@' in v and '.' in v:
                    email_count += 1
        
        ratio = len(values[:100]) / 100 if len(values) >= 100 else 1
        
        if numeric_count / len(values[:100]) > ratio * 0.8:
            return "numeric"
        elif date_count / len(values[:100]) > ratio * 0.5:
            return "date"
        elif email_count / len(values[:100]) > ratio * 0.5:
            return "email"
        else:
            return "string"
