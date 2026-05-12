"""
╔══════════════════════════════════════════════════════════════════════════════════════════════════════════════╗
║                          Hermes MSTAR: 动态记忆切换                                ║
║                                                                                  ║
║  任务切换时自动切换专用记忆池                                                   ║
╚══════════════════════════════════════════════════════════════════════════════════════════════════════════════╝
"""

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass
class MemoryContext:
    """
    记忆上下文
    """
    task_type: str                    # 当前任务类型
    active_programs: list[str]       # 活跃程序列表
    context_summary: str              # 上下文摘要
    switch_count: int = 0            # 切换次数
    timestamp: str = ""
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()
    
    def to_dict(self) -> dict:
        return {
            "task_type": self.task_type,
            "active_programs": self.active_programs,
            "context_summary": self.context_summary,
            "switch_count": self.switch_count,
            "timestamp": self.timestamp,
        }


class DynamicMemorySwitcher:
    """
    动态记忆切换器
    
    职责:
    1. 检测任务类型切换
    2. 保存当前任务上下文
    3. 激活新任务专用记忆池
    4. 管理跨任务关键信息
    """
    
    def __init__(self, storage_dir: Path | str = None):
        if storage_dir is None:
            storage_dir = Path.home() / ".hermes/mstar/memory_switch"
        
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        self.context_file = self.storage_dir / "current_context.json"
        self.history_file = self.storage_dir / "switch_history.jsonl"
        self.cross_task_file = self.storage_dir / "cross_task_memory.json"
        
        self.history_file.touch(exist_ok=True)
        
        # 加载当前上下文
        self._current_context: MemoryContext | None = None
        self._cross_task_memory: dict = {}
        self._load()
    
    def _load(self):
        """加载状态"""
        # 加载当前上下文
        if self.context_file.exists():
            try:
                data = json.loads(self.context_file.read_text())
                self._current_context = MemoryContext(**data)
            except Exception:
                pass
        
        # 加载跨任务记忆
        if self.cross_task_file.exists():
            try:
                self._cross_task_memory = json.loads(self.cross_task_file.read_text())
            except Exception:
                self._cross_task_memory = {}
    
    def _save(self):
        """保存状态"""
        # 保存当前上下文
        if self._current_context:
            self.context_file.write_text(
                json.dumps(self._current_context.to_dict(), indent=2, ensure_ascii=False),
                encoding="utf-8"
            )
        
        # 保存跨任务记忆
        self.cross_task_file.write_text(
            json.dumps(self._cross_task_memory, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )
    
    def switch(
        self,
        new_task_type: str,
        active_programs: list[str],
        context_summary: str = "",
    ) -> MemoryContext:
        """
        切换任务上下文
        
        Args:
            new_task_type: 新任务类型
            active_programs: 新任务活跃的程序
            context_summary: 上下文摘要
            
        Returns:
            新的 MemoryContext
        """
        # 检查是否需要切换
        if self._current_context and self._current_context.task_type == new_task_type:
            # 同类型任务，更新上下文
            self._current_context.active_programs = active_programs
            self._current_context.context_summary = context_summary
            self._current_context.timestamp = datetime.now().isoformat()
            self._save()
            return self._current_context
        
        # 记录切换历史
        if self._current_context:
            self._save_switch_history(
                self._current_context.task_type,
                new_task_type,
                self._current_context.context_summary,
            )
        
        # 提取跨任务关键信息
        self._extract_cross_task_info(context_summary)
        
        # 创建新上下文
        self._current_context = MemoryContext(
            task_type=new_task_type,
            active_programs=active_programs,
            context_summary=context_summary,
            switch_count=(self._current_context.switch_count + 1 
                         if self._current_context else 1),
        )
        
        self._save()
        return self._current_context
    
    def _save_switch_history(
        self,
        from_type: str,
        to_type: str,
        context_summary: str,
    ):
        """保存切换历史"""
        entry = {
            "from_type": from_type,
            "to_type": to_type,
            "context_summary": context_summary[:200],
            "timestamp": datetime.now().isoformat(),
        }
        
        with open(self.history_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    
    def _extract_cross_task_info(self, context_summary: str):
        """提取跨任务关键信息"""
        # 简单实现：提取实体和关键决策
        if not context_summary:
            return
        
        # TODO: 使用 NLP 提取关键实体
        # 暂时保存摘要
        key_info = {
            "timestamp": datetime.now().isoformat(),
            "summary": context_summary[:500],
        }
        
        # 保留最近 10 条
        if "recent_info" not in self._cross_task_memory:
            self._cross_task_memory["recent_info"] = []
        
        self._cross_task_memory["recent_info"].append(key_info)
        self._cross_task_memory["recent_info"] = self._cross_task_memory["recent_info"][-10:]
    
    def get_current_context(self) -> MemoryContext | None:
        """获取当前上下文"""
        return self._current_context
    
    def get_cross_task_memory(self, key: str = None) -> Any:
        """获取跨任务记忆"""
        if key:
            return self._cross_task_memory.get(key)
        return self._cross_task_memory.copy()
    
    def get_switch_history(self, limit: int = 20) -> list[dict]:
        """获取切换历史"""
        history = []
        
        with open(self.history_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    history.append(json.loads(line))
        
        return history[-limit:]
    
    def get_task_distribution(self) -> dict[str, int]:
        """获取任务分布统计"""
        distribution: dict[str, int] = {}
        
        with open(self.history_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    entry = json.loads(line)
                    task_type = entry.get("to_type", "unknown")
                    distribution[task_type] = distribution.get(task_type, 0) + 1
        
        return distribution


# ═══════════════════════════════════════════════════════════════════════════════════════
# Module-level convenience
# ═══════════════════════════════════════════════════════════════════════════════════════

_switcher: DynamicMemorySwitcher | None = None


def get_switcher() -> DynamicMemorySwitcher:
    """获取默认切换器"""
    global _switcher
    if _switcher is None:
        _switcher = DynamicMemorySwitcher()
    return _switcher


__all__ = [
    "DynamicMemorySwitcher",
    "MemoryContext",
    "get_switcher",
]
