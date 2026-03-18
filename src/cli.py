"""CLI 入口"""
import typer
import os
import sys
from pathlib import Path
from typing import Optional
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent))

from agents.profiler import ProfilerAgent
from agents.mapper import MapperAgent
from agents.generator import GeneratorAgent
from agents.executor import ExecutorAgent
from agents.merger import MergerAgent
from core.state import StateManager
from core.config import ETLConfig

app = typer.Typer(help="ETL Pipeline CLI")
console = Console()

@app.command()
def run(
    input_dir: str = typer.Option("./data/inputs", help="输入目录"),
    output_dir: str = typer.Option("./data/outputs", help="输出目录"),
    template: Optional[str] = typer.Option(None, help="ETL 模板文件"),
    use_llm: bool = typer.Option(True, help="是否使用 LLM"),
):
    """运行 ETL Pipeline"""
    console.print("[bold blue]🔄 ETL Pipeline Started[/bold blue]")
    
    # 创建输出目录
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    # 1. 扫描文件
    console.print("\n[bold]Step 1:[/bold] 扫描文件...")
    profiler = ProfilerAgent()
    profiles = profiler.scan_directory(input_dir)
    console.print(f"  ✓ 找到 {len(profiles)} 个文件")
    
    # 2. 字段映射
    console.print("\n[bold]Step 2:[/bold] 字段映射...")
    mapper = MapperAgent()
    mappings = mapper.propose_mapping(profiles)
    console.print(f"  ✓ 生成 {len(mappings)} 个映射")
    
    # 3. 生成 ETL 脚本
    console.print("\n[bold]Step 3:[/bold] 生成 ETL 脚本...")
    generator = GeneratorAgent()
    # TODO: 从模板或交互获取用户指令
    user_instructions = "normalize all dates, strip whitespace"
    
    scripts = []
    for profile in profiles:
        script = generator.generate_script(profile, {'mappings': []}, user_instructions)
        scripts.append(script)
    console.print(f"  ✓ 生成 {len(scripts)} 个脚本")
    
    # 4. 执行脚本
    console.print("\n[bold]Step 4:[/bold] 执行脚本...")
    executor = ExecutorAgent()
    
    results = []
    for i, (profile, script) in enumerate(zip(profiles, scripts)):
        output_path = os.path.join(output_dir, f"{profile['file_id']}_output.xlsx")
        result = executor.execute(script.script, profile['file_path'], output_path)
        results.append({
            'file_id': profile['file_id'],
            'output_path': output_path,
            'success': result.success
        })
        console.print(f"  [{i+1}/{len(profiles)}] {'✓' if result.success else '✗'} {profile['file_name']}")
    
    # 5. 合并
    console.print("\n[bold]Step 5:[/bold] 合并文件...")
    merger = MergerAgent()
    successful = [r for r in results if r['success']]
    
    if successful:
        merge_result = merger.merge(successful, output_dir, "merged_output")
        console.print(f"  ✓ 合并完成: {merge_result['total_rows']} 行")
    else:
        console.print("[red]  ✗ 没有成功文件可合并[/red]")

@app.command()
def init(
    data_dir: str = typer.Option("./data", help="数据目录"),
):
    """初始化 ETL 项目目录"""
    dirs = [data_dir, f"{data_dir}/inputs", f"{data_dir}/outputs", "./templates"]
    
    for d in dirs:
        Path(d).mkdir(parents=True, exist_ok=True)
        console.print(f"  ✓ 创建目录: {d}")
    
    console.print("\n[bold green]初始化完成！[/bold green]")

@app.command()
def template(
    save_name: str = typer.Option(..., help="模板名称"),
    input_dir: str = typer.Option("./data/inputs", help="输入目录"),
):
    """保存当前配置为模板"""
    # TODO: 实现模板保存功能
    console.print(f"[yellow]保存模板: {save_name}[/yellow]")

if __name__ == "__main__":
    app()
