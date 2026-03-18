"""状态管理与持久化"""
import sqlite3
import json
from datetime import datetime
from typing import Optional, Dict, Any, List
from pathlib import Path
from dataclasses import dataclass, asdict
from enum import Enum

class TaskState(Enum):
    PENDING = "pending"
    PROFILING = "profiling"
    PROFILED = "profiled"
    MAPPING = "mapping"
    MAPPED = "mapped"
    APPROVED = "approved"
    GENERATING = "generating"
    GENERATED = "generated"
    EXECUTING = "executing"
    VALIDATED = "validated"
    FAILED = "failed"
    RETRYING = "retrying"
    AWAITING_HUMAN = "awaiting_human"
    MERGED = "merged"

@dataclass
class FileTask:
    """单个文件的任务状态"""
    file_id: str
    file_path: str
    state: TaskState = TaskState.PENDING
    profile: Optional[Dict] = None
    mapping: Optional[Dict] = None
    etl_script: Optional[str] = None
    output_path: Optional[str] = None
    error: Optional[str] = None
    retry_count: int = 0
    created_at: str = ""
    updated_at: str = ""
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
        self.updated_at = datetime.now().isoformat()

class StateManager:
    """状态管理器"""
    
    def __init__(self, db_path: str = "./etl_state.db"):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """初始化数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS file_tasks (
                file_id TEXT PRIMARY KEY,
                file_path TEXT NOT NULL,
                state TEXT NOT NULL,
                profile TEXT,
                mapping TEXT,
                etl_script TEXT,
                output_path TEXT,
                error TEXT,
                retry_count INTEGER DEFAULT 0,
                created_at TEXT,
                updated_at TEXT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pipeline_runs (
                run_id TEXT PRIMARY KEY,
                started_at TEXT,
                completed_at TEXT,
                status TEXT,
                total_files INTEGER,
                success_files INTEGER,
                failed_files INTEGER
            )
        """)
        conn.commit()
        conn.close()
    
    def save_task(self, task: FileTask):
        """保存任务状态"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO file_tasks 
            (file_id, file_path, state, profile, mapping, etl_script, 
             output_path, error, retry_count, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            task.file_id, task.file_path, task.state.value,
            json.dumps(task.profile) if task.profile else None,
            json.dumps(task.mapping) if task.mapping else None,
            task.etl_script, task.output_path, task.error,
            task.retry_count, task.created_at, task.updated_at
        ))
        conn.commit()
        conn.close()
    
    def get_task(self, file_id: str) -> Optional[FileTask]:
        """获取任务状态"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM file_tasks WHERE file_id = ?", (file_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return FileTask(
                file_id=row["file_id"],
                file_path=row["file_path"],
                state=TaskState(row["state"]),
                profile=json.loads(row["profile"]) if row["profile"] else None,
                mapping=json.loads(row["mapping"]) if row["mapping"] else None,
                etl_script=row["etl_script"],
                output_path=row["output_path"],
                error=row["error"],
                retry_count=row["retry_count"],
                created_at=row["created_at"],
                updated_at=row["updated_at"]
            )
        return None
    
    def get_all_tasks(self) -> List[FileTask]:
        """获取所有任务"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM file_tasks ORDER BY created_at")
        rows = cursor.fetchall()
        conn.close()
        tasks = []
        for row in rows:
            tasks.append(FileTask(
                file_id=row["file_id"],
                file_path=row["file_path"],
                state=TaskState(row["state"]),
                profile=json.loads(row["profile"]) if row["profile"] else None,
                mapping=json.loads(row["mapping"]) if row["mapping"] else None,
                etl_script=row["etl_script"],
                output_path=row["output_path"],
                error=row["error"],
                retry_count=row["retry_count"],
                created_at=row["created_at"],
                updated_at=row["updated_at"]
            ))
        return tasks
