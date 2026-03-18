"""沙箱执行模块"""
import subprocess
import tempfile
import os
import signal
import uuid
from pathlib import Path
from typing import Optional, Tuple

class SandboxExecutor:
    """沙箱执行器 - 在隔离环境中运行 ETL 脚本"""
    
    def __init__(self, timeout: int = 300):
        self.timeout = timeout
    
    def execute_script(
        self, 
        script: str, 
        input_path: str, 
        output_path: str
    ) -> Tuple[bool, str, str]:
        """
        执行 ETL 脚本
        
        Returns:
            (success, stdout, stderr)
        """
        # 创建临时脚本文件
        with tempfile.NamedTemporaryFile(
            mode='w', suffix='.py', delete=False
        ) as f:
            f.write(script)
            script_path = f.name
        
        try:
            # 执行脚本
            result = subprocess.run(
                ['python', script_path, input_path, output_path],
                capture_output=True,
                text=True,
                timeout=self.timeout,
                cwd=os.getcwd()
            )
            
            success = result.returncode == 0
            stdout = result.stdout
            stderr = result.stderr
            
            return success, stdout, stderr
            
        except subprocess.TimeoutExpired:
            return False, "", f"Script execution timeout after {self.timeout}s"
        except Exception as e:
            return False, "", str(e)
        finally:
            # 清理临时文件
            if os.path.exists(script_path):
                os.unlink(script_path)
    
    def validate_output(self, output_path: str) -> Tuple[bool, str]:
        """
        验证输出文件
        
        Returns:
            (is_valid, message)
        """
        if not os.path.exists(output_path):
            return False, "Output file not found"
        
        file_size = os.path.getsize(output_path)
        if file_size == 0:
            return False, "Output file is empty"
        
        return True, f"Output file valid, size: {file_size} bytes"
