"""ETL Generator Agent - 生成 ETL 脚本"""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import json


@dataclass
class ETLScript:
    """ETL 脚本"""
    file_id: str
    script: str
    assumptions: List[str]
    warnings: List[str]


class GeneratorAgent:
    """
    Agent 3: ETL Script Generator
    根据映射清单和用户指令生成 ETL 脚本
    """
    
    def __init__(self, llm_client=None):
        self.llm = llm_client
    
    def generate_script(
        self,
        file_profile: Dict[str, Any],
        mapping_manifest: Dict[str, Any],
        user_instructions: str
    ) -> ETLScript:
        """
        生成 ETL 脚本
        
        Args:
            file_profile: 文件的 profile
            mapping_manifest: 映射清单
            user_instructions: 用户指令
        
        Returns:
            ETL 脚本
        """
        file_id = file_profile['file_id']
        
        if not self.llm:
            return self._generate_simple_script(file_profile, mapping_manifest, user_instructions)
        
        # 构建 prompt
        prompt = self._build_generator_prompt(
            file_profile, mapping_manifest, user_instructions
        )
        
        # 调用 LLM
        response = self.llm.invoke(prompt)
        
        # 解析脚本
        return self._parse_script_response(file_id, response, file_profile)
    
    def generate_scripts_batch(
        self,
        profiles: List[Dict[str, Any]],
        mapping_manifest: Dict[str, Any],
        user_instructions: str
    ) -> List[ETLScript]:
        """
        批量生成 ETL 脚本
        
        Args:
            profiles: 所有文件的 profile 列表
            mapping_manifest: 映射清单
            user_instructions: 用户指令
        
        Returns:
            ETL 脚本列表
        """
        scripts = []
        for profile in profiles:
            script = self.generate_script(profile, mapping_manifest, user_instructions)
            scripts.append(script)
        return scripts
    
    def _generate_simple_script(
        self,
        file_profile: Dict[str, Any],
        mapping_manifest: Dict[str, Any],
        user_instructions: str
    ) -> ETLScript:
        """生成简单脚本（无 LLM）"""
        file_id = file_profile['file_id']
        file_path = file_profile['file_path']
        file_name = file_profile['file_name']
        columns = file_profile.get('profile', {}).get('columns', [])
        
        # 简单映射
        mappings = mapping_manifest.get('mappings', [])
        
        # 构建列映射
        column_mapping = {}
        for mapping in mappings:
            source = mapping.get('sources', [])
            target = mapping.get('target', '')
            if source and target:
                for col in columns:
                    if col['name'] in source:
                        column_mapping[col['name']] = target
        
        # 生成脚本
        script = f'''"""ETL Script for {file_name}"""
import pandas as pd
import sys
import json
from pathlib import Path


def main(input_path: str, output_path: str):
    """Execute ETL transformation
    
    Args:
        input_path: Path to input file
        output_path: Path to output file
    """
    # 读取文件
    ext = Path(input_path).suffix.lower()
    
    if ext in ['.xlsx', '.xls']:
        df = pd.read_excel(input_path)
    elif ext == '.csv':
        df = pd.read_csv(input_path)
    elif ext == '.json':
        df = pd.read_json(input_path)
    elif ext == '.parquet':
        df = pd.read_parquet(input_path)
    else:
        raise ValueError(f"Unsupported file type: {{ext}}")
    
    # 列映射
    column_mapping = {json.dumps(column_mapping) if column_mapping else '{}'}
    df = df.rename(columns=column_mapping)
    
    # 处理用户指令: {user_instructions}
    # TODO: Add custom transformations based on user_instructions
    
    # 确保输出目录存在
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    # 保存
    output_ext = Path(output_path).suffix.lower()
    if output_ext == '.parquet':
        df.to_parquet(output_path, index=False)
    elif output_ext == '.csv':
        df.to_csv(output_path, index=False)
    else:
        df.to_excel(output_path, index=False)
    
    print(f"Processed {{len(df)}} rows, {{len(df.columns)}} columns")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python script.py <input_path> <output_path>")
        sys.exit(1)
    input_path, output_path = sys.argv[1], sys.argv[2]
    main(input_path, output_path)
'''
        
        return ETLScript(
            file_id=file_id,
            script=script,
            assumptions=['列名匹配', '数据类型兼容'],
            warnings=['简单映射可能不准确']
        )
    
    def _build_generator_prompt(
        self,
        file_profile: Dict[str, Any],
        mapping_manifest: Dict[str, Any],
        user_instructions: str
    ) -> str:
        """构建生成器 prompt"""
        file_name = file_profile['file_name']
        columns = file_profile.get('profile', {}).get('columns', [])
        
        columns_text = "\n".join([
            f"- {col['name']}: {col['type']} (null: {col['null_ratio']*100:.1f}%)"
            for col in columns
        ])
        
        mappings = mapping_manifest.get('mappings', [])
        mappings_text = "\n".join([
            f"- {m['target']} <- {', '.join(m['sources'])}"
            for m in mappings
        ])
        
        prompt = f"""You are an ETL script generator. Generate a Python script that:

1. Reads the file: {file_name}
2. Applies the following field mappings:
{mappings_text}
3. Executes these user instructions:
{user_instructions}

File columns:
{columns_text}

Requirements:
- Use pandas for data processing
- Script should accept 2 command-line args: input_path and output_path
- Handle errors explicitly, no silent failures
- Include comments explaining assumptions
- Output to Excel (.xlsx) or Parquet (.parquet) format

Output only the Python code, no explanations. Start with ```python and end with ```"""
        return prompt
    
    def _parse_script_response(
        self,
        file_id: str,
        response: str,
        file_profile: Dict[str, Any]
    ) -> ETLScript:
        """解析脚本响应"""
        # 提取代码
        if '```python' in response:
            script = response.split('```python')[1].split('```')[0]
        elif '```' in response:
            script = response.split('```')[1].split('```')[0]
        else:
            script = response
        
        return ETLScript(
            file_id=file_id,
            script=script.strip(),
            assumptions=['LLM 生成的假设'],
            warnings=[]
        )
    
    def save_script(self, etl_script: ETLScript, output_path: str) -> None:
        """保存 ETL 脚本到文件"""
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(etl_script.script)
    
    def load_script(self, input_path: str, file_id: str = "unknown") -> ETLScript:
        """从文件加载 ETL 脚本"""
        with open(input_path, 'r', encoding='utf-8') as f:
            script = f.read()
        
        return ETLScript(
            file_id=file_id,
            script=script,
            assumptions=[],
            warnings=[]
        )
    
    def validate_script(self, script: str) -> Dict[str, Any]:
        """验证脚本基本语法"""
        import ast
        
        try:
            ast.parse(script)
            return {
                'valid': True,
                'errors': []
            }
        except SyntaxError as e:
            return {
                'valid': False,
                'errors': [str(e)]
            }
