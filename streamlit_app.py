"""Streamlit Web 界面"""
import streamlit as st
import os
import json
import pandas as pd
from pathlib import Path
from datetime import datetime

# 添加 src 目录到路径
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from agents.profiler import ProfilerAgent
from agents.mapper import MapperAgent
from agents.generator import GeneratorAgent
from agents.executor import ExecutorAgent
from agents.merger import MergerAgent
from core.state import StateManager, TaskState
from core.config import ETLConfig

# 页面配置
st.set_page_config(
    page_title="ETL Pipeline",
    page_icon="🔄",
    layout="wide"
)

# 初始化状态
if 'state_manager' not in st.session_state:
    st.session_state.state_manager = StateManager()
if 'config' not in st.session_state:
    st.session_state.config = ETLConfig()
if 'stage' not in st.session_state:
    st.session_state.stage = 'input'  # input, mapping, etl, execute, merge

st.title("🔄 ETL Pipeline Builder")

# 侧边栏
with st.sidebar:
    st.header("⚙️ 配置")
    
    input_dir = st.text_input("输入目录", value="./data/inputs")
    output_dir = st.text_input("输出目录", value="./data/outputs")
    
    st.divider()
    
    st.subheader("🤖 LLM 配置")
    use_llm = st.toggle("启用 LLM", value=True)
    if use_llm:
        api_key = st.text_input("OpenAI API Key", type="password")
        model = st.selectbox("模型", ["gpt-4", "gpt-3.5-turbo", "claude-3-opus"])
    
    st.divider()
    
    st.subheader("⚡ 执行配置")
    max_retries = st.slider("最大重试次数", 1, 5, 3)
    timeout = st.slider("超时时间(秒)", 60, 600, 300)

# 主流程
tab1, tab2, tab3, tab4 = st.tabs(["📁 输入", "🏷️ 映射", "⚙️ ETL", "📊 合并"])

# Tab 1: 输入
with tab1:
    st.header("📁 文件输入")
    
    if st.button("🔍 扫描文件"):
        with st.spinner("扫描中..."):
            profiler = ProfilerAgent()
            try:
                profiles = profiler.scan_directory(input_dir)
                st.session_state.profiles = profiles
                st.success(f"找到 {len(profiles)} 个文件")
                
                # 显示文件列表
                for p in profiles:
                    with st.expander(f"📄 {p['file_name']}"):
                        st.json(p)
                        
            except Exception as e:
                st.error(f"错误: {e}")

# Tab 2: 映射
with tab2:
    st.header("🏷️ 字段映射")
    
    if 'profiles' not in st.session_state:
        st.warning("请先扫描文件")
    else:
        target_schema = st.text_area("目标 Schema 提示（可选）", height=100)
        
        if st.button("🤖 生成映射"):
            with st.spinner("生成映射中..."):
                mapper = MapperAgent()
                try:
                    mappings = mapper.propose_mapping(
                        st.session_state.profiles, 
                        target_schema or None
                    )
                    st.session_state.mappings = mappings
                    st.success("映射生成完成")
                    
                    # 显示映射
                    for m in mappings:
                        st.write(f"**{m.target_field}** <- {', '.join(m.source_fields)}")
                        
                except Exception as e:
                    st.error(f"错误: {e}")
        
        if 'mappings' in st.session_state:
            if st.button("✅ 确认映射"):
                st.session_state.stage = 'etl'
                st.rerun()

# Tab 3: ETL
with tab3:
    st.header("⚙️ ETL 规则")
    
    if 'mappings' not in st.session_state:
        st.warning("请先确认映射")
    else:
        user_instructions = st.text_area(
            "ETL 指令", 
            height=150,
            placeholder="例如：normalize dates to ISO 8601, strip whitespace from strings, drop rows where customer_id is null"
        )
        
        if st.button("🚀 生成 ETL 脚本"):
            with st.spinner("生成脚本中..."):
                generator = GeneratorAgent()
                executor = ExecutorAgent(max_retries=max_retries, timeout=timeout)
                
                scripts = []
                for profile in st.session_state.profiles:
                    script = generator.generate_script(
                        profile, 
                        {'mappings': [{'target': m.target_field, 'sources': m.source_fields} for m in st.session_state.mappings]},
                        user_instructions
                    )
                    scripts.append({
                        'file_id': profile['file_id'],
                        'script': script.script,
                        'input_path': profile['file_path'],
                        'output_path': os.path.join(output_dir, f"{profile['file_id']}_output.xlsx")
                    })
                
                st.session_state.scripts = scripts
                st.success(f"生成 {len(scripts)} 个脚本")
                
                # 显示脚本
                for s in scripts:
                    with st.expander(f"📜 {s['file_id']}"):
                        st.code(s['script'], language='python')
        
        if 'scripts' in st.session_state:
            if st.button("▶️ 执行所有脚本"):
                progress_bar = st.progress(0)
                results = []
                
                for i, s in enumerate(st.session_state.scripts):
                    progress_bar.progress((i + 1) / len(st.session_state.scripts))
                    
                    result = executor.execute(
                        s['script'], 
                        s['input_path'], 
                        s['output_path']
                    )
                    results.append({
                        'file_id': s['file_id'],
                        'output_path': s['output_path'],
                        'success': result.success,
                        'error': result.error
                    })
                
                st.session_state.results = results
                
                # 显示结果
                for r in results:
                    if r['success']:
                        st.success(f"✅ {r['file_id']}")
                    else:
                        st.error(f"❌ {r['file_id']}: {r['error']}")

# Tab 4: 合并
with tab4:
    st.header("📊 合并输出")
    
    if 'results' not in st.session_state:
        st.warning("请先执行 ETL 脚本")
    else:
        successful_files = [r for r in st.session_state.results if r['success']]
        
        if not successful_files:
            st.error("没有成功的文件可合并")
        else:
            st.info(f"可合并 {len(successful_files)} 个文件")
            
            output_name = st.text_input("输出文件名", value="merged_output")
            
            if st.button("🔗 合并文件"):
                with st.spinner("合并中..."):
                    merger = MergerAgent()
                    result = merger.merge(
                        successful_files,
                        output_dir,
                        output_name
                    )
                    
                    if result['success']:
                        st.success(f"合并完成！")
                        st.write(f"📊 总行数: {result['total_rows']}")
                        st.write(f"📋 总列数: {result['total_columns']}")
                        
                        # 下载链接
                        col1, col2 = st.columns(2)
                        with col1:
                            st.download_button(
                                "📥 下载 Excel",
                                open(result['excel_path'], 'rb'),
                                f"{output_name}.xlsx",
                                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                            )
                        with col2:
                            st.download_button(
                                "📥 下载 Parquet",
                                open(result['parquet_path'], 'rb'),
                                f"{output_name}.parquet",
                                "application/octet-stream"
                            )
                        
                        # 一致性报告
                        with st.expander("📋 一致性报告"):
                            st.json(result['consistency'])
                    else:
                        st.error(f"合并失败: {result['error']}")
