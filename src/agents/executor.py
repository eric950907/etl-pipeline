"""Executor Agent - 执行与调试"""
import os
from typing import Tuple, Dict, Any, Optional
from dataclasses import dataclass
import traceback

from ..core.sandbox import SandboxExecutor


@dataclass
class ExecutionResult:
    """执行结果"""
    success: bool
    stdout: str
    stderr: str
    output_path: Optional[str]
    error: Optional[str]
    retry_count: int


class ExecutorAgent:
    """
    Agent 4: Executor/Debugger
    在沙箱中执行 ETL 脚本，处理错误和重试
    """
    
    def __init__(self, max_retries: int = 3, timeout: int = 300):
        self.max_retries = max_retries
        self.sandbox = SandboxExecutor(timeout=timeout)
        self.last_result: Optional[ExecutionResult] = None
    
    def execute(
        self,
        script: str,
        input_path: str,
        output_path: str,
        llm_client=None
    ) -> ExecutionResult:
        """
        执行 ETL 脚本
        
        Args:
            script: ETL 脚本内容
            input_path: 输入文件路径
            output_path: 输出文件路径
            llm_client: LLM 客户端（用于调试）
        
        Returns:
            执行结果
        """
        retry_count = 0
        current_script = script
        last_error = None
        stdout = ""
        
        while retry_count < self.max_retries:
            # 执行脚本
            success, stdout, stderr = self.sandbox.execute_script(
                current_script, input_path, output_path
            )
            
            if success:
                # 验证输出
                is_valid, message = self.sandbox.validate_output(output_path)
                
                if is_valid:
                    result = ExecutionResult(
                        success=True,
                        stdout=stdout,
                        stderr=stderr,
                        output_path=output_path,
                        error=None,
                        retry_count=retry_count
                    )
                    self.last_result = result
                    return result
                else:
                    # 输出验证失败
                    last_error = f"Output validation failed: {message}"
                    stderr += "\n" + last_error
            else:
                last_error = stderr if stderr else "Unknown error"
            
            # 如果失败且有 LLM，尝试修复
            if not success and llm_client and retry_count < self.max_retries - 1:
                current_script = self._fix_script(current_script, last_error, llm_client)
            
            retry_count += 1
        
        # 最终失败
        result = ExecutionResult(
            success=False,
            stdout=stdout,
            stderr=last_error or "Max retries exceeded",
            output_path=None,
            error=last_error,
            retry_count=retry_count
        )
        self.last_result = result
        return result
    
    def execute_batch(
        self,
        scripts: list,
        input_paths: list,
        output_dir: str,
        llm_client=None
    ) -> Dict[str, Any]:
        """
        批量执行 ETL 脚本
        
        Args:
            scripts: ETL 脚本列表 (可以是 str 或 ETLScript)
            input_paths: 输入文件路径列表
            output_dir: 输出目录
            llm_client: LLM 客户端
        
        Returns:
            批量执行结果
        """
        results = []
        
        for i, (script, input_path) in enumerate(zip(scripts, input_paths)):
            # 提取 script 内容
            if hasattr(script, 'script'):
                script_content = script.script
                file_id = script.file_id
            else:
                script_content = script
                file_id = f"file_{i}"
            
            # 构建输出路径
            input_name = os.path.splitext(os.path.basename(input_path))[0]
            output_path = os.path.join(output_dir, f"{input_name}_output.xlsx")
            
            # 执行
            result = self.execute(script_content, input_path, output_path, llm_client)
            
            results.append({
                'file_id': file_id,
                'input_path': input_path,
                'output_path': result.output_path,
                'success': result.success,
                'error': result.error,
                'retry_count': result.retry_count
            })
        
        # 统计
        success_count = sum(1 for r in results if r['success'])
        
        return {
            'total': len(results),
            'success': success_count,
            'failed': len(results) - success_count,
            'results': results
        }
    
    def _fix_script(
        self,
        script: str,
        error: str,
        llm_client
    ) -> str:
        """使用 LLM 修复脚本"""
        prompt = f"""The following ETL script failed with this error:

Error: {error}

Script:
{script}

Fix the script to handle this error. Return only the fixed Python code, wrapped in ```python tags."""
        
        response = llm_client.invoke(prompt)
        
        # 提取修复后的脚本
        if '```python' in response:
            return response.split('```python')[1].split('```')[0]
        elif '```' in response:
            return response.split('```')[1].split('```')[0]
        
        return script
    
    def validate_with_checks(
        self,
        output_path: str,
        expected_columns: list,
        min_rows: int = 1
    ) -> Tuple[bool, str]:
        """
        使用额外检查验证输出
        
        Args:
            output_path: 输出文件路径
            expected_columns: 期望的列
            min_rows: 最小行数
        
        Returns:
            (is_valid, message)
        """
        import pandas as pd
        
        if not os.path.exists(output_path):
            return False, "Output file not found"
        
        # 读取输出
        ext = output_path.split('.')[-1].lower()
        
        try:
            if ext == 'parquet':
                df = pd.read_parquet(output_path)
            else:
                df = pd.read_excel(output_path)
        except Exception as e:
            return False, f"Cannot read output file: {e}"
        
        # 检查行数
        if len(df) < min_rows:
            return False, f"Expected at least {min_rows} rows, got {len(df)}"
        
        # 检查列
        missing_cols = set(expected_columns) - set(df.columns)
        if missing_cols:
            return False, f"Missing columns: {missing_cols}"
        
        return True, f"Valid output: {len(df)} rows, {len(df.columns)} columns"
    
    def dry_run(
        self,
        script: str,
        input_path: str,
        max_rows: int = 10
    ) -> Dict[str, Any]:
        """
        试运行 - 只处理前 N 行
        
        Args:
            script: ETL 脚本
            input_path: 输入文件
            max_rows: 最大行数
        
        Returns:
            试运行结果
        """
        # 创建一个修改版的脚本，只读取前 N 行
        modified_script = script.replace(
            'pd.read_excel(input_path)',
            f'pd.read_excel(input_path, nrows={max_rows})'
        ).replace(
            'pd.read_csv(input_path)',
            f'pd.read_csv(input_path, nrows={max_rows})'
        ).replace(
            'pd.read_parquet(input_path)',
            f'pd.read_parquet(input_path).head({max_rows})'
        )
        
        output_path = '/tmp/etl_dry_run_output.parquet'
        
        success, stdout, stderr = self.sandbox.execute_script(
            modified_script, input_path, output_path
        )
        
        return {
            'success': success,
            'stdout': stdout,
            'stderr': stderr,
            'max_rows': max_rows
        }
    
    def get_last_result(self) -> Optional[ExecutionResult]:
        """获取上次执行结果"""
        return self.last_result
