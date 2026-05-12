"""
╔══════════════════════════════════════════════════════════════════════════════════════════════════════╗
║                          Hermes MSTAR: Mutator                                     ║
║                                                                                  ║
║  MSTAR 程序变异器 - 基于变异提案生成新程序                                        ║
╚══════════════════════════════════════════════════════════════════════════════════════════════╝
"""

import hashlib
import json
import random
import re
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any


class MutationType(Enum):
    """变异类型"""
    # Schema 变异
    SCHEMA_FIELD_ADD = "schema_field_add"
    SCHEMA_FIELD_REMOVE = "schema_field_remove"
    SCHEMA_FIELD_MODIFY = "schema_field_modify"
    
    # Logic 变异
    LOGIC_READ_MODIFY = "logic_read_modify"
    LOGIC_WRITE_MODIFY = "logic_write_modify"
    LOGIC_QUERY_ADD = "logic_query_add"
    
    # Instructions 变异
    KEYWORD_ADD = "keyword_add"
    KEYWORD_REMOVE = "keyword_remove"
    KEYWORD_REPLACE = "keyword_replace"
    THRESHOLD_ADJUST = "threshold_adjust"
    PRIORITY_ADJUST = "priority_adjust"
    GUIDANCE_MODIFY = "guidance_modify"
    
    # 组合变异
    CROSSOVER = "crossover"           # 两个程序交叉
    ENSEMBLE = "ensemble"             # 集成多个程序
    
    # 随机变异
    RANDOM_CHANGE = "random_change"


@dataclass
class MutationResult:
    """
    变异结果
    """
    parent_id: str                   # 父程序 ID
    child_id: str                    # 子程序 ID
    mutation_type: MutationType       # 变异类型
    
    # 变化详情
    changes: list[dict] = field(default_factory=list)  # 变化列表
    
    # 元数据
    timestamp: str = ""
    success: bool = False
    error_message: str = ""
    
    def to_dict(self) -> dict:
        return {
            "parent_id": self.parent_id,
            "child_id": self.child_id,
            "mutation_type": self.mutation_type.value,
            "changes": self.changes,
            "timestamp": self.timestamp,
            "success": self.success,
            "error_message": self.error_message,
        }


class Mutator:
    """
    MSTAR Mutator - 程序变异器
    
    职责:
    1. 应用单点变异
    2. 执行交叉变异
    3. 生成随机变异
    4. 应用 Reflector 提案
    """
    
    # 变异配置
    MAX_KEYWORDS = 10               # 最大关键词数
    MIN_KEYWORDS = 1                # 最小关键词数
    MIN_THRESHOLD = 0.1             # 最低阈值
    MAX_THRESHOLD = 0.9             # 最高阈值
    MIN_PRIORITY = 0                # 最低优先级
    MAX_PRIORITY = 100              # 最高优先级
    
    def __init__(self, storage_dir: Path | str = None):
        if storage_dir is None:
            storage_dir = Path.home() / ".hermes/mstar/mutator"
        
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        self.mutations_file = self.storage_dir / "mutations.jsonl"
        self.mutations_file.touch(exist_ok=True)
    
    def mutate(
        self,
        program: dict,
        mutation_type: MutationType | str,
        **kwargs,
    ) -> tuple[dict, MutationResult]:
        """
        执行变异
        
        Args:
            program: MemoryProgram JSON
            mutation_type: 变异类型或变异提案
            **kwargs: 额外参数
            
        Returns:
            tuple[dict, MutationResult]: (新程序, 变异结果)
        """
        # 生成子程序 ID
        timestamp = datetime.now().isoformat()
        parent_id = program.get("program_id", "unknown")
        child_id = self._generate_child_id(parent_id)
        
        # 复制程序
        child = self._copy_program(program, child_id, parent_id)
        
        # 应用变异
        if isinstance(mutation_type, str):
            try:
                mutation_type = MutationType(mutation_type)
            except ValueError:
                mutation_type = MutationType.RANDOM_CHANGE
        
        # 添加变异历史（在标准化 mutation_type 后）
        child["evolution"]["mutation_history"] = [
            *program.get("evolution", {}).get("mutation_history", []),
            {
                "mutation_type": mutation_type.value,
                "timestamp": timestamp,
                "parent_id": parent_id,
            }
        ]
        
        try:
            changes = self._apply_mutation(child, mutation_type, **kwargs)
            
            result = MutationResult(
                parent_id=parent_id,
                child_id=child_id,
                mutation_type=mutation_type,
                changes=changes,
                timestamp=timestamp,
                success=True,
            )
        except Exception as e:
            result = MutationResult(
                parent_id=parent_id,
                child_id=child_id,
                mutation_type=mutation_type,
                changes=[],
                timestamp=timestamp,
                success=False,
                error_message=str(e),
            )
        
        self._save_mutation(result)
        return child, result
    
    def apply_proposal(
        self,
        program: dict,
        proposal: dict,
    ) -> tuple[dict, MutationResult]:
        """
        应用 Reflector 提案
        
        Args:
            program: MemoryProgram JSON
            proposal: MutationProposal dict
            
        Returns:
            tuple[dict, MutationResult]
        """
        mutation_type = proposal.get("mutation_type", "random_change")
        
        # 构建 kwargs
        kwargs = {
            "target": proposal.get("target_component"),
            "current": proposal.get("current_value"),
            "proposed": proposal.get("proposed_value"),
        }
        
        return self.mutate(program, mutation_type, **kwargs)
    
    def crossover(
        self,
        program1: dict,
        program2: dict,
    ) -> tuple[dict, MutationResult]:
        """
        交叉变异 - 组合两个程序的优点
        
        Args:
            program1: 父程序 1
            program2: 父程序 2
            
        Returns:
            tuple[dict, MutationResult]
        """
        # 生成子程序 ID
        timestamp = datetime.now().isoformat()
        child_id = self._generate_child_id("crossover")
        
        # 复制 program1 作为基础
        child = self._copy_program(program1, child_id, program1.get("program_id"))
        
        changes = []
        
        # 随机选择 program2 的某些部分
        if random.random() > 0.5:
            # 使用 program2 的 schema
            if "schema" in program2:
                changes.append({
                    "type": "schema_crossover",
                    "from": program2.get("program_id"),
                    "value": "schema",
                })
                child["schema"] = program2["schema"].copy()
        
        if random.random() > 0.5:
            # 使用 program2 的 keywords
            if "instructions" in program2 and "trigger_keywords" in program2["instructions"]:
                changes.append({
                    "type": "keywords_crossover",
                    "from": program2.get("program_id"),
                    "value": program2["instructions"]["trigger_keywords"][:3],
                })
                if "instructions" not in child:
                    child["instructions"] = {}
                child["instructions"]["trigger_keywords"] = (
                    program2["instructions"]["trigger_keywords"][:3]
                )
        
        if random.random() > 0.5:
            # 使用 program2 的 logic
            if "logic" in program2:
                changes.append({
                    "type": "logic_crossover",
                    "from": program2.get("program_id"),
                    "value": "logic",
                })
                child["logic"] = program2["logic"].copy()
        
        # 更新进化信息
        child["evolution"]["parent_id"] = program1.get("program_id")
        child["evolution"]["lineage"] = (
            program1.get("evolution", {}).get("lineage", []) +
            [program2.get("program_id")]
        )
        
        result = MutationResult(
            parent_id=f"{program1.get('program_id')}+{program2.get('program_id')}",
            child_id=child_id,
            mutation_type=MutationType.CROSSOVER,
            changes=changes,
            timestamp=timestamp,
            success=True,
        )
        
        self._save_mutation(result)
        return child, result
    
    def random_mutate(self, program: dict) -> tuple[dict, MutationResult]:
        """
        随机变异
        
        Args:
            program: MemoryProgram JSON
            
        Returns:
            tuple[dict, MutationResult]
        """
        # 随机选择变异类型
        mutation_types = [
            MutationType.KEYWORD_ADD,
            MutationType.KEYWORD_REMOVE,
            MutationType.THRESHOLD_ADJUST,
            MutationType.PRIORITY_ADJUST,
            MutationType.GUIDANCE_MODIFY,
        ]
        
        mutation_type = random.choice(mutation_types)
        
        return self.mutate(program, mutation_type)
    
    def _apply_mutation(
        self,
        program: dict,
        mutation_type: MutationType,
        **kwargs,
    ) -> list[dict]:
        """应用具体变异"""
        changes = []
        
        if mutation_type == MutationType.KEYWORD_ADD:
            new_keyword = kwargs.get("proposed", self._random_keyword())
            keywords = program.setdefault("instructions", {}).setdefault(
                "trigger_keywords", []
            )
            if new_keyword not in keywords:
                keywords.append(new_keyword)
                changes.append({
                    "type": "keyword_add",
                    "value": new_keyword,
                })
        
        elif mutation_type == MutationType.KEYWORD_REMOVE:
            keywords = program.get("instructions", {}).get("trigger_keywords", [])
            if keywords:
                removed = random.choice(keywords)
                keywords.remove(removed)
                changes.append({
                    "type": "keyword_remove",
                    "value": removed,
                })
        
        elif mutation_type == MutationType.KEYWORD_REPLACE:
            keywords = program.get("instructions", {}).get("trigger_keywords", [])
            if keywords:
                old = random.choice(keywords)
                new = kwargs.get("proposed", self._random_keyword())
                idx = keywords.index(old)
                keywords[idx] = new
                changes.append({
                    "type": "keyword_replace",
                    "old": old,
                    "new": new,
                })
        
        elif mutation_type == MutationType.THRESHOLD_ADJUST:
            current = program.get("instructions", {}).get("confidence_threshold", 0.5)
            # 随机调整 ±0.1
            delta = random.uniform(-0.1, 0.1)
            new_threshold = max(
                self.MIN_THRESHOLD,
                min(self.MAX_THRESHOLD, current + delta)
            )
            program.setdefault("instructions", {})["confidence_threshold"] = round(new_threshold, 2)
            changes.append({
                "type": "threshold_adjust",
                "old": current,
                "new": new_threshold,
            })
        
        elif mutation_type == MutationType.PRIORITY_ADJUST:
            current = program.get("instructions", {}).get("priority", 50)
            # 随机调整 ±10
            delta = random.randint(-10, 10)
            new_priority = max(
                self.MIN_PRIORITY,
                min(self.MAX_PRIORITY, current + delta)
            )
            program.setdefault("instructions", {})["priority"] = new_priority
            changes.append({
                "type": "priority_adjust",
                "old": current,
                "new": new_priority,
            })
        
        elif mutation_type == MutationType.GUIDANCE_MODIFY:
            current = program.get("instructions", {}).get("agent_guidance", "")
            new_guidance = kwargs.get("proposed", current + " [Enhanced]")
            program["instructions"]["agent_guidance"] = new_guidance[:500]
            changes.append({
                "type": "guidance_modify",
                "old_length": len(current),
                "new_length": len(new_guidance),
            })
        
        elif mutation_type == MutationType.LOGIC_READ_MODIFY:
            current = program.get("logic", {}).get("read_template", "")
            new = kwargs.get("proposed", current)
            program.setdefault("logic", {})["read_template"] = new
            changes.append({
                "type": "logic_read_modify",
                "changed": True,
            })
        
        elif mutation_type == MutationType.LOGIC_WRITE_MODIFY:
            current = program.get("logic", {}).get("write_template", "")
            new = kwargs.get("proposed", current)
            program.setdefault("logic", {})["write_template"] = new
            changes.append({
                "type": "logic_write_modify",
                "changed": True,
            })
        
        elif mutation_type == MutationType.SCHEMA_FIELD_ADD:
            new_field = {
                "name": f"field_{len(program.get('schema', {}).get('fields', []))}",
                "type": "str",
            }
            program.setdefault("schema", {}).setdefault("fields", []).append(new_field)
            changes.append({
                "type": "schema_field_add",
                "field": new_field,
            })
        
        # 更新进化信息
        program["evolution"]["mutation_count"] = (
            program["evolution"].get("mutation_count", 0) + 1
        )
        program["evolution"]["last_mutation"] = mutation_type.value
        program["evolution"]["updated_at"] = datetime.now().isoformat()
        
        return changes
    
    def _copy_program(
        self,
        program: dict,
        child_id: str,
        parent_id: str,
    ) -> dict:
        """复制程序创建子程序"""
        import copy
        child = copy.deepcopy(program)
        
        child["program_id"] = child_id
        child["status"] = "evaluating"
        
        # 更新进化信息
        child["evolution"] = {
            "program_id": child_id,
            "version": program.get("evolution", {}).get("version", 0) + 1,
            "parent_id": parent_id,
            "root_id": program.get("evolution", {}).get("root_id", parent_id),
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "fitness_score": program.get("evolution", {}).get("fitness_score", 0.5),  # 继承父程序适应度
            "episode_count": 0,
            "success_count": 0,
            "mutation_count": 0,
            "last_mutation": None,
            "lineage": program.get("evolution", {}).get("lineage", []) + [parent_id],
            "mutation_history": [],  # 将在 mutate 方法中添加
        }
        
        return child
    
    def _generate_child_id(self, parent_id: str) -> str:
        """生成子程序 ID"""
        content = f"{parent_id}{time.time()}{random.random()}"
        return f"{parent_id}_mut{random.randint(1000, 9999)}"
    
    def _random_keyword(self) -> str:
        """生成随机关键词"""
        keywords = [
            "相关", "类似", "查询", "搜索", "问题", "帮助",
            "检查", "分析", "建议", "优化", "修复", "确认",
            "详情", "详细", "具体", "总结", "概括", "解释",
        ]
        return random.choice(keywords)
    
    def _save_mutation(self, result: MutationResult):
        """保存变异结果"""
        with open(self.mutations_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(result.to_dict()) + "\n")
    
    def get_mutation_stats(self) -> dict:
        """获取变异统计"""
        stats = {
            "total_mutations": 0,
            "successful": 0,
            "failed": 0,
            "by_type": {},
        }
        
        with open(self.mutations_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    data = json.loads(line)
                    stats["total_mutations"] += 1
                    if data["success"]:
                        stats["successful"] += 1
                    else:
                        stats["failed"] += 1
                    
                    mt = data["mutation_type"]
                    stats["by_type"][mt] = stats["by_type"].get(mt, 0) + 1
        
        return stats


# ═══════════════════════════════════════════════════════════════════════════════════════
#  Module-level convenience
# ═══════════════════════════════════════════════════════════════════════════════════════

_mutator: Mutator | None = None


def get_mutator() -> Mutator:
    """获取默认 Mutator"""
    global _mutator
    if _mutator is None:
        _mutator = Mutator()
    return _mutator


__all__ = [
    "Mutator",
    "MutationResult",
    "MutationType",
    "get_mutator",
]
