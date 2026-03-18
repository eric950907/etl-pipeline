"""Mapper Agent - 字段映射 (LLM)"""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import json


@dataclass
class FieldMapping:
    """字段映射"""
    source_fields: List[str]
    target_field: str
    confidence: float
    reasoning: str


class MapperAgent:
    """
    Agent 2: Mapper
    使用 LLM 提议标准化的目标 schema
    """
    
    def __init__(self, llm_client=None):
        self.llm = llm_client
    
    def propose_mapping(
        self, 
        profiles: List[Dict[str, Any]],
        target_schema_hint: Optional[str] = None
    ) -> List[FieldMapping]:
        """
        基于文件 profile 提议字段映射
        
        Args:
            profiles: 所有文件的 profile 列表
            target_schema_hint: 目标 schema 提示（可选）
        
        Returns:
            字段映射列表
        """
        if not self.llm:
            # 无 LLM 时返回简单映射
            return self._simple_mapping(profiles)
        
        # 提取所有文件的字段
        all_fields = self._extract_all_fields(profiles)
        
        # 调用 LLM 进行智能映射
        prompt = self._build_mapping_prompt(all_fields, target_schema_hint)
        response = self.llm.invoke(prompt)
        
        return self._parse_mapping_response(response, all_fields)
    
    def _simple_mapping(self, profiles: List[Dict[str, Any]]) -> List[FieldMapping]:
        """简单映射（无 LLM 时使用）"""
        # 收集所有字段
        all_fields = self._extract_all_fields(profiles)
        
        # 简单去重 + 标准化
        mappings = []
        seen_targets = set()
        
        for fields in all_fields:
            for field in fields:
                # 简单标准化：转为小写，下划线分隔
                normalized = field.lower().strip().replace(' ', '_').replace('-', '_')
                
                if normalized not in seen_targets:
                    seen_targets.add(normalized)
                    mappings.append(FieldMapping(
                        source_fields=[field],
                        target_field=normalized,
                        confidence=0.8,
                        reasoning="Simple normalization"
                    ))
        
        return mappings
    
    def _extract_all_fields(self, profiles: List[Dict[str, Any]]) -> List[List[str]]:
        """提取所有文件的字段列表"""
        all_fields = []
        
        for profile in profiles:
            pf = profile.get('profile', {})
            if pf and 'columns' in pf:
                fields = [col['name'] for col in pf['columns']]
                all_fields.append(fields)
        
        return all_fields
    
    def _build_mapping_prompt(
        self, 
        all_fields: List[List[str]],
        hint: Optional[str]
    ) -> str:
        """构建映射提示"""
        fields_text = "\n".join([
            f"File {i+1}: {', '.join(fields)}"
            for i, fields in enumerate(all_fields)
        ])
        
        prompt = f"""You are a data mapping expert. Given the following fields from multiple files, 
identify which fields represent the same data and should be mapped to a canonical field name.

{fields_text}

{f"Target schema hint: {hint}" if hint else ""}

Output a JSON array of mappings, where each mapping has:
- source_fields: array of source field names that map to the same target
- target_field: the canonical target field name
- confidence: confidence score 0-1

Example:
[
  {{"source_fields": ["Customer Name", "cust_name", "CUSTOMER"], "target_field": "customer_name", "confidence": 0.95}},
  {{"source_fields": ["Email", "email_address"], "target_field": "email", "confidence": 0.98}}
]

Provide only the JSON array, no other text."""
        return prompt
    
    def _parse_mapping_response(
        self, 
        response: str,
        all_fields: List[List[str]]
    ) -> List[FieldMapping]:
        """解析 LLM 响应"""
        try:
            # 尝试提取 JSON
            if '```json' in response:
                json_str = response.split('```json')[1].split('```')[0]
            elif '```' in response:
                json_str = response.split('```')[1].split('```')[0]
            else:
                json_str = response
            
            data = json.loads(json_str.strip())
            
            return [
                FieldMapping(
                    source_fields=m['source_fields'],
                    target_field=m['target_field'],
                    confidence=m.get('confidence', 0.9),
                    reasoning=m.get('reasoning', 'LLM mapping')
                )
                for m in data
            ]
        except Exception as e:
            print(f"Error parsing mapping response: {e}")
            return self._simple_mapping_from_response(response, all_fields)
    
    def _simple_mapping_from_response(
        self, 
        response: str,
        all_fields: List[List[str]]
    ) -> List[FieldMapping]:
        """从原始响应中提取简单映射"""
        mappings = []
        
        for fields in all_fields:
            for field in fields:
                normalized = field.lower().strip().replace(' ', '_').replace('-', '_')
                mappings.append(FieldMapping(
                    source_fields=[field],
                    target_field=normalized,
                    confidence=0.7,
                    reasoning="Fallback mapping"
                ))
        
        return mappings
    
    def create_mapping_manifest(
        self, 
        mappings: List[FieldMapping],
        profiles: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """创建映射清单"""
        manifest = {
            'version': '1.0',
            'mappings': [
                {
                    'target': m.target_field,
                    'sources': m.source_fields,
                    'confidence': m.confidence,
                    'reasoning': m.reasoning
                }
                for m in mappings
            ],
            'files': [
                {
                    'file_id': p['file_id'],
                    'file_path': p['file_path'],
                    'file_name': p['file_name']
                }
                for p in profiles
            ]
        }
        
        return manifest
    
    def save_manifest(self, manifest: Dict[str, Any], output_path: str) -> None:
        """保存映射清单到文件"""
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)
    
    def load_manifest(self, input_path: str) -> Dict[str, Any]:
        """从文件加载映射清单"""
        with open(input_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def validate_mapping(
        self, 
        mappings: List[FieldMapping], 
        profiles: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """验证映射完整性"""
        # 收集所有源字段
        all_source_fields = set()
        for profile in profiles:
            pf = profile.get('profile', {})
            if pf and 'columns' in pf:
                for col in pf['columns']:
                    all_source_fields.add(col['name'])
        
        # 收集所有映射的源字段
        mapped_fields = set()
        for m in mappings:
            for sf in m.source_fields:
                mapped_fields.add(sf)
        
        # 找出未映射的字段
        unmapped = all_source_fields - mapped_fields
        
        return {
            'total_source_fields': len(all_source_fields),
            'mapped_fields': len(mapped_fields),
            'unmapped_fields': list(unmapped),
            'is_complete': len(unmapped) == 0
        }
