"""
╔══════════════════════════════════════════════════════════════════════════════════════╗
║                          Hermes MSTAR: MemoryProgram Protocol                    ║
║                                                                                  ║
║  基于 MSTAR (arxiv:2604.11811) 的统一记忆格式                                    ║
║  MemoryProgram = Schema + Logic + Instructions                                    ║
╚══════════════════════════════════════════════════════════════════════════════════════╝

核心概念:
    MemoryProgram 是 Hermes 记忆系统的统一格式
    每个程序包含:
        - Schema: 定义存储什么
        - Logic: 定义如何读写
        - Instructions: Agent 使用指导
        - Evolution: 进化元数据
"""

from __future__ import annotations

import json
import hashlib
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Protocol, runtime_checkable


# ═══════════════════════════════════════════════════════════════════════════════════════
#  Storage Types (MSTAR Schema)
# ═══════════════════════════════════════════════════════════════════════════════════════

class StorageType(Enum):
    """记忆存储类型"""
    VECTOR       = "vector"       # 向量存储 (语义搜索)
    TEMPORAL     = "temporal"     # 时序存储 (对话历史)
    SEMANTIC     = "semantic"     # 语义存储 (概念关联)
    STRUCTURED   = "structured"   # 结构化存储 (键值对)
    PROCEDURAL   = "procedural"   # 程序化存储 (技能/本能)


class TaskDomain(Enum):
    """任务领域分类 (MSTAR 任务专用化)"""
    CODING       = "coding"       # 编程任务
    RESEARCH     = "research"     # 研究任务
    CREATIVE     = "creative"     # 创意任务
    ANALYSIS     = "analysis"     # 分析任务
    GENERAL      = "general"      # 通用任务
    SYSTEM       = "system"       # 系统任务


class ProgramStatus(Enum):
    """程序状态"""
    ACTIVE       = "active"       # 活跃使用
    EVALUATING   = "evaluating"  # 评估中
    DEPRECATED   = "deprecated"  # 已废弃
    EXPERIMENTAL = "experimental" # 实验性


class FitnessLevel(Enum):
    """适应度等级"""
    EXCELLENT    = "excellent"    # ≥0.8
    GOOD         = "good"         # ≥0.6
    FAIR         = "fair"        # ≥0.4
    POOR         = "poor"         # <0.4


# ═══════════════════════════════════════════════════════════════════════════════════════
#  MemoryProgram Core Structure
# ═══════════════════════════════════════════════════════════════════════════════════════

@dataclass
class Schema:
    """
    Schema: 定义存储什么 (MSTAR Memory Program Component 1)
    
    Example:
        schema = Schema(
            name="correction_storage",
            fields=[
                Field(name="uuid", type="str", required=True),
                Field(name="wrong_answer", type="str", required=True),
                Field(name="correct_answer", type="str", required=True),
            ],
            storage_type=StorageType.STRUCTURED,
        )
    """
    name: str                           # Schema 名称
    description: str = ""               # Schema 描述
    fields: list[dict] = field(default_factory=list)  # 字段定义
    storage_type: StorageType = StorageType.STRUCTURED
    domain: TaskDomain = TaskDomain.GENERAL
    parent_program: str | None = None   # 父程序 (进化链)
    
    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "fields": self.fields,
            "storage_type": self.storage_type.value,
            "domain": self.domain.value,
            "parent_program": self.parent_program,
        }


@dataclass
class Logic:
    """
    Logic: 定义如何读写 (MSTAR Memory Program Component 2)
    
    Example:
        logic = Logic(
            read_template="SELECT * FROM corrections WHERE trigger LIKE '%{query}%'",
            write_template="INSERT INTO corrections VALUES ({uuid}, {wrong}, {correct})",
            query_fields=["trigger_keywords", "context"],
            response_template="Based on past mistakes: {correct_answer}",
        )
    """
    read_template: str = ""             # 读取模板
    write_template: str = ""            # 写入模板
    query_fields: list[str] = field(default_factory=list)  # 支持的查询字段
    response_template: str = ""         # 响应模板
    preconditions: list[str] = field(default_factory=list)  # 前置条件
    postconditions: list[str] = field(default_factory=list)  # 后置条件
    
    def to_dict(self) -> dict:
        return {
            "read_template": self.read_template,
            "write_template": self.write_template,
            "query_fields": self.query_fields,
            "response_template": self.response_template,
            "preconditions": self.preconditions,
            "postconditions": self.postconditions,
        }


@dataclass
class Instructions:
    """
    Instructions: Agent 使用指导 (MSTAR Memory Program Component 3)
    
    Example:
        instructions = Instructions(
            trigger_keywords=["错误", "修复", "bug"],
            usage_examples=[
                "用户说: '我之前犯过这个错误'",
                "查询 correction_program, 返回 correct_answer",
            ],
            agent_guidance="When user triggers error keywords, consult this memory first.",
        )
    """
    trigger_keywords: list[str] = field(default_factory=list)  # 触发关键词
    usage_examples: list[str] = field(default_factory=list)    # 使用示例
    agent_guidance: str = ""          # Agent 指导
    confidence_threshold: float = 0.5   # 置信度阈值
    priority: int = 0                  # 优先级 (更高更优先)
    
    def to_dict(self) -> dict:
        return {
            "trigger_keywords": self.trigger_keywords,
            "usage_examples": self.usage_examples,
            "agent_guidance": self.agent_guidance,
            "confidence_threshold": self.confidence_threshold,
            "priority": self.priority,
        }


@dataclass
class Evolution:
    """
    Evolution: 进化元数据
    
    Tracks the evolutionary history of this memory program.
    """
    program_id: str                    # 唯一标识
    version: int = 1                  # 版本号
    parent_id: str | None = None      # 父程序 ID
    root_id: str | None = None        # 根程序 ID (溯源)
    created_at: str = ""              # 创建时间
    updated_at: str = ""              # 更新时间
    
    # Fitness metrics (MSTAR)
    fitness_score: float = 0.0         # 适应度分数 [0, 1]
    episode_count: int = 0             # 评估次数
    success_count: int = 0             # 成功次数
    
    # Mutation tracking
    mutation_count: int = 0            # 变异次数
    last_mutation: str | None = None   # 上次变异类型
    lineage: list[str] = field(default_factory=list)  # 进化链
    mutation_history: list[dict] = field(default_factory=list)  # 变异历史记录
    
    def to_dict(self) -> dict:
        return {
            "program_id": self.program_id,
            "version": self.version,
            "parent_id": self.parent_id,
            "root_id": self.root_id,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "fitness_score": self.fitness_score,
            "episode_count": self.episode_count,
            "success_count": self.success_count,
            "mutation_count": self.mutation_count,
            "last_mutation": self.last_mutation,
            "lineage": self.lineage,
            "mutation_history": self.mutation_history,
        }
    
    @property
    def success_rate(self) -> float:
        """计算成功率"""
        if self.episode_count == 0:
            return 0.0
        return self.success_count / self.episode_count
    
    @property
    def fitness_level(self) -> FitnessLevel:
        """获取适应度等级"""
        if self.fitness_score >= 0.8:
            return FitnessLevel.EXCELLENT
        elif self.fitness_score >= 0.6:
            return FitnessLevel.GOOD
        elif self.fitness_score >= 0.4:
            return FitnessLevel.FAIR
        else:
            return FitnessLevel.POOR


@dataclass
class QualityGates:
    """
    Quality Gates: 质量门禁状态
    
    Tracks the status of each quality gate.
    """
    compile_status: str = "pending"     # pending/passed/failed
    runtime_status: str = "pending"    # pending/passed/failed
    logic_status: str = "pending"      # pending/passed/failed
    quality_status: str = "pending"    # pending/passed/failed
    
    compile_errors: list[str] = field(default_factory=list)
    runtime_errors: list[str] = field(default_factory=list)
    logic_errors: list[str] = field(default_factory=list)
    quality_errors: list[str] = field(default_factory=list)
    
    last_check: str = ""               # 上次检查时间
    
    def all_passed(self) -> bool:
        return all([
            self.compile_status == "passed",
            self.runtime_status == "passed",
            self.logic_status == "passed",
            self.quality_status == "passed",
        ])
    
    def to_dict(self) -> dict:
        return {
            "compile_status": self.compile_status,
            "runtime_status": self.runtime_status,
            "logic_status": self.logic_status,
            "quality_status": self.quality_status,
            "compile_errors": self.compile_errors,
            "runtime_errors": self.runtime_errors,
            "logic_errors": self.logic_errors,
            "quality_errors": self.quality_errors,
            "last_check": self.last_check,
        }


# ═══════════════════════════════════════════════════════════════════════════════════════
#  MemoryProgram Main Class
# ═══════════════════════════════════════════════════════════════════════════════════════

@dataclass
class MemoryProgram:
    """
    ╔══════════════════════════════════════════════════════════════════════════════════════╗
    ║                              MemoryProgram                                        ║
    ║                                                                                  ║
    ║  基于 MSTAR (arxiv:2604.11811) 的统一记忆格式                                     ║
    ║                                                                                  ║
    ║  Components:                                                                     ║
    ║      1. Schema     - 定义存储什么                                                 ║
    ║      2. Logic      - 定义如何读写                                                 ║
    ║      3. Instructions - Agent 使用指导                                              ║
    ║      4. Evolution  - 进化元数据                                                   ║
    ║      5. Quality    - 质量门禁                                                    ║
    ╚══════════════════════════════════════════════════════════════════════════════════════╝
    
    Example:
        program = MemoryProgram(
            program_id="correction_001",
            name="Self-Improving Correction Memory",
            description="Stores user corrections to avoid repeating mistakes",
            schema=Schema(
                name="correction",
                fields=[
                    {"name": "uuid", "type": "str", "required": True},
                    {"name": "wrong", "type": "str", "required": True},
                    {"name": "correct", "type": "str", "required": True},
                ],
                storage_type=StorageType.STRUCTURED,
            ),
            logic=Logic(
                read_template="Find correction for: {query}",
                write_template="Add correction: {uuid} -> {correct}",
            ),
            instructions=Instructions(
                trigger_keywords=["错误", "修复", "wrong"],
                agent_guidance="When user corrects you, store in this memory.",
            ),
            evolution=Evolution(program_id="correction_001"),
            quality=QualityGates(),
            source_system="self-improving",
            source_file="corrections.md",
        )
    """
    # Identity
    program_id: str                    # 唯一标识
    name: str                          # 程序名称
    description: str = ""             # 程序描述
    
    # MSTAR Components
    schema: Schema = field(default_factory=Schema)
    logic: Logic = field(default_factory=Logic)
    instructions: Instructions = field(default_factory=Instructions)
    evolution: Evolution = field(default_factory=Evolution)
    quality: QualityGates = field(default_factory=QualityGates)
    
    # Metadata
    source_system: str = ""           # 来源系统
    source_file: str = ""             # 来源文件
    status: ProgramStatus = ProgramStatus.ACTIVE
    
    # Tags for organization
    tags: list[str] = field(default_factory=list)
    
    def __post_init__(self):
        """初始化后处理"""
        # 生成 program_id 如果为空
        if not self.program_id:
            self.program_id = self._generate_id()
        
        # 初始化时间戳
        if not self.evolution.created_at:
            now = datetime.now().isoformat()
            self.evolution.created_at = now
            self.evolution.updated_at = now
            self.evolution.program_id = self.program_id
    
    def _generate_id(self) -> str:
        """生成唯一 ID"""
        content = f"{self.name}{time.time()}"
        return hashlib.md5(content.encode()).hexdigest()[:12]
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "program_id": self.program_id,
            "name": self.name,
            "description": self.description,
            "schema": self.schema.to_dict(),
            "logic": self.logic.to_dict(),
            "instructions": self.instructions.to_dict(),
            "evolution": self.evolution.to_dict(),
            "quality": self.quality.to_dict(),
            "source_system": self.source_system,
            "source_file": self.source_file,
            "status": self.status.value,
            "tags": self.tags,
        }
    
    def to_json(self, indent: int = 2) -> str:
        """转换为 JSON 字符串"""
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)
    
    @classmethod
    def from_dict(cls, data: dict) -> "MemoryProgram":
        """从字典创建"""
        # 解析枚举
        if "storage_type" in data.get("schema", {}):
            data["schema"]["storage_type"] = StorageType(data["schema"]["storage_type"])
        if "domain" in data.get("schema", {}):
            data["schema"]["domain"] = TaskDomain(data["schema"]["domain"])
        if "status" in data:
            data["status"] = ProgramStatus(data["status"])
        
        return cls(
            program_id=data["program_id"],
            name=data["name"],
            description=data.get("description", ""),
            schema=Schema(**data.get("schema", {})),
            logic=Logic(**data.get("logic", {})),
            instructions=Instructions(**data.get("instructions", {})),
            evolution=Evolution(**data.get("evolution", {})),
            quality=QualityGates(**data.get("quality", {})),
            source_system=data.get("source_system", ""),
            source_file=data.get("source_file", ""),
            status=data.get("status", ProgramStatus.ACTIVE),
            tags=data.get("tags", []),
        )
    
    @classmethod
    def from_json(cls, json_str: str) -> "MemoryProgram":
        """从 JSON 创建"""
        return cls.from_dict(json.loads(json_str))
    
    def update_fitness(self, success: bool, episode_data: dict | None = None):
        """
        更新适应度分数 (MSTAR fitness evaluation)
        
        Args:
            success: 任务是否成功
            episode_data: 任务 episode 数据
        """
        self.evolution.episode_count += 1
        if success:
            self.evolution.success_count += 1
        
        # 指数移动平均更新
        alpha = 0.3  # 平滑因子
        if self.evolution.episode_count == 1:
            self.evolution.fitness_score = 1.0 if success else 0.0
        else:
            new_score = 1.0 if success else 0.0
            self.evolution.fitness_score = (
                alpha * new_score + 
                (1 - alpha) * self.evolution.fitness_score
            )
        
        self.evolution.updated_at = datetime.now().isoformat()
    
    def trigger(self, query: str) -> dict:
        """
        检查是否应该触发此记忆程序
        
        Args:
            query: 用户查询
            
        Returns:
            dict: {"trigger": bool, "confidence": float, "matched_keywords": list}
        """
        query_lower = query.lower()
        matched = []
        
        for keyword in self.instructions.trigger_keywords:
            if keyword.lower() in query_lower:
                matched.append(keyword)
        
        confidence = len(matched) / max(len(self.instructions.trigger_keywords), 1)
        
        return {
            "trigger": confidence >= self.instructions.confidence_threshold,
            "confidence": confidence,
            "matched_keywords": matched,
            "priority": self.instructions.priority,
        }
    
    def evolve(self, parent_id: str, mutation_type: str) -> "MemoryProgram":
        """
        创建进化后的子程序
        
        Args:
            parent_id: 父程序 ID
            mutation_type: 变异类型
            
        Returns:
            MemoryProgram: 新的子程序
        """
        child_data = self.to_dict()
        
        # 更新进化信息
        child_data["program_id"] = self._generate_id()
        child_data["evolution"] = {
            "program_id": child_data["program_id"],
            "version": self.evolution.version + 1,
            "parent_id": parent_id,
            "root_id": self.evolution.root_id or parent_id,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "fitness_score": 0.0,
            "episode_count": 0,
            "success_count": 0,
            "mutation_count": self.evolution.mutation_count + 1,
            "last_mutation": mutation_type,
            "lineage": self.evolution.lineage + [parent_id],
        }
        
        child_data["source_system"] = "mstar-evolution"
        child_data["status"] = ProgramStatus.EVALUATING.value
        
        return MemoryProgram.from_dict(child_data)
    
    def __repr__(self) -> str:
        return f"MemoryProgram(id={self.program_id}, name={self.name}, fitness={self.evolution.fitness_score:.2f})"


# ═══════════════════════════════════════════════════════════════════════════════════════
#  Registry Entry
# ═══════════════════════════════════════════════════════════════════════════════════════

@dataclass
class RegistryEntry:
    """
    Registry 中存储的条目
    """
    program: MemoryProgram
    storage_path: Path
    
    def to_dict(self) -> dict:
        return {
            "program": self.program.to_dict(),
            "storage_path": str(self.storage_path),
        }


# ═══════════════════════════════════════════════════════════════════════════════════════
#  Export
# ═══════════════════════════════════════════════════════════════════════════════════════

__all__ = [
    "MemoryProgram",
    "Schema",
    "Logic",
    "Instructions",
    "Evolution",
    "QualityGates",
    "RegistryEntry",
    "StorageType",
    "TaskDomain",
    "ProgramStatus",
    "FitnessLevel",
]
