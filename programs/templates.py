"""
╔══════════════════════════════════════════════════════════════════════════════════════════════╗
║                          Hermes MSTAR: 预定义程序模板                              ║
║                                                                                  ║
║  基于现有系统迁移的 MemoryProgram 模板                                            ║
╚══════════════════════════════════════════════════════════════════════════════════════╝
"""

from memory_program import (
    MemoryProgram,
    Schema,
    Logic,
    Instructions,
    Evolution,
    QualityGates,
    StorageType,
    TaskDomain,
    ProgramStatus,
)


# ═══════════════════════════════════════════════════════════════════════════════════════
#  Self-Improving Correction Program Template
# ═══════════════════════════════════════════════════════════════════════════════════════

def create_correction_program() -> MemoryProgram:
    """
    创建 Self-Improving 纠正记忆程序
    
    迁移自: ~/.hermes/self-improving/corrections.md
    """
    return MemoryProgram(
        program_id="correction_001",
        name="Self-Improving Correction Memory",
        description="Stores user corrections to avoid repeating mistakes. "
                    "When user corrects you, store the wrong→correct mapping.",
        schema=Schema(
            name="correction",
            description="User correction record",
            fields=[
                {"name": "uuid", "type": "str", "required": True, "description": "Unique ID"},
                {"name": "date", "type": "str", "required": True, "description": "Correction date"},
                {"name": "type", "type": "str", "required": True, "description": "Error type"},
                {"name": "scope", "type": "str", "required": True, "description": "Global or project scope"},
                {"name": "wrong", "type": "str", "required": True, "description": "What I got wrong"},
                {"name": "correct", "type": "str", "required": True, "description": "Correct answer"},
                {"name": "source", "type": "str", "required": True, "description": "How discovered"},
                {"name": "status", "type": "str", "required": True, "description": "Effective/Tentative/Deprecated"},
                {"name": "trigger_count", "type": "int", "required": False, "description": "Times triggered"},
                {"name": "success_count", "type": "int", "required": False, "description": "Times succeeded"},
            ],
            storage_type=StorageType.STRUCTURED,
            domain=TaskDomain.SYSTEM,
        ),
        logic=Logic(
            read_template="Find corrections matching: {query}",
            write_template="Add correction: {uuid} → {correct}",
            query_fields=["wrong", "correct", "type", "keywords"],
            response_template="Past mistake: {wrong}. Correct: {correct}",
        ),
        instructions=Instructions(
            trigger_keywords=["纠正", "错误", "不对", "wrong", "mistake", "修正"],
            usage_examples=[
                "User: '你之前说错了，应该是...'",
                "Store: uuid, wrong→correct, date",
                "Future: When similar query, return stored correct answer",
            ],
            agent_guidance="When user corrects you, immediately store in correction_program. "
                          "Before responding, check if query matches any stored correction.",
            confidence_threshold=0.3,
            priority=80,
        ),
        evolution=Evolution(
            program_id="correction_001",
            created_at="2026-05-12T00:00:00",
            fitness_score=1.0,
            episode_count=2,
            success_count=2,
        ),
        quality=QualityGates(
            compile_status="passed",
            runtime_status="passed",
            logic_status="passed",
            quality_status="passed",
            last_check="2026-05-12T00:00:00",
        ),
        source_system="self-improving",
        source_file="corrections.md",
        tags=["correction", "learning", "user-feedback"],
    )


# ═══════════════════════════════════════════════════════════════════════════════════════
#  Homunculus Instinct Program Template
# ═══════════════════════════════════════════════════════════════════════════════════════

def create_instinct_program(instinct_id: str, instinct_data: dict) -> MemoryProgram:
    """
    创建 Homunculus 本能程序
    
    迁移自: ~/.hermes/homunculus/instincts/
    """
    # 从本能数据提取信息
    trigger_keywords = instinct_data.get("trigger_keywords", [])
    if not trigger_keywords and "trigger" in instinct_data:
        # trigger 可能是逗号分隔的字符串
        trigger = instinct_data.get("trigger", "")
        if isinstance(trigger, str):
            trigger_keywords = [k.strip() for k in trigger.split(",")]
    
    description = instinct_data.get("description", "")
    if not description:
        description = f"Instinct: {instinct_data.get('id', instinct_id)}"
    
    return MemoryProgram(
        program_id=f"instinct_{instinct_id[:8]}",
        name=instinct_data.get("name", f"Instinct {instinct_id[:8]}"),
        description=description,
        schema=Schema(
            name="instinct",
            description="Workflow optimization instinct",
            fields=[
                {"name": "instinct_id", "type": "str", "required": True},
                {"name": "trigger_keywords", "type": "list", "required": True},
                {"name": "action", "type": "str", "required": True},
                {"name": "confidence", "type": "float", "required": True},
                {"name": "domain", "type": "str", "required": True},
            ],
            storage_type=StorageType.PROCEDURAL,
            domain=TaskDomain.SYSTEM,
        ),
        logic=Logic(
            read_template="Match instinct for: {query}",
            write_template="Update instinct: {instinct_id}",
            query_fields=["query", "context"],
            response_template="Execute instinct: {action}",
        ),
        instructions=Instructions(
            trigger_keywords=trigger_keywords,
            usage_examples=[
                f"User query matches: {', '.join(trigger_keywords[:3])}",
                f"Execute action: {instinct_data.get('action', 'N/A')}",
            ],
            agent_guidance=instinct_data.get("guidance", "Execute instinct workflow when triggered."),
            confidence_threshold=instinct_data.get("confidence_threshold", 0.5),
            priority=60,
        ),
        evolution=Evolution(
            program_id=f"instinct_{instinct_id[:8]}",
            created_at=instinct_data.get("created_at", "2026-05-12T00:00:00"),
            fitness_score=instinct_data.get("fitness", 0.5),
            episode_count=0,
            success_count=0,
        ),
        quality=QualityGates(
            compile_status="passed",
            runtime_status="passed",
            logic_status="passed",
            quality_status="passed",
        ),
        source_system="homunculus",
        source_file=f"instincts/{instinct_id}",
        tags=["instinct", "workflow", "automation"],
    )


# ═══════════════════════════════════════════════════════════════════════════════════════
#  Skill Program Template
# ═══════════════════════════════════════════════════════════════════════════════════════

def create_skill_program(skill_name: str, skill_data: dict) -> MemoryProgram:
    """
    创建 Skill 程序
    
    迁移自: ~/.hermes/skills/{category}/{skill_name}/SKILL.md
    """
    return MemoryProgram(
        program_id=f"skill_{skill_name.replace('-', '_')[:16]}",
        name=skill_data.get("name", skill_name),
        description=skill_data.get("description", ""),
        schema=Schema(
            name="skill",
            description="Reusable skill with triggers and workflows",
            fields=[
                {"name": "name", "type": "str", "required": True},
                {"name": "description", "type": "str", "required": True},
                {"name": "trigger_words", "type": "list", "required": False},
                {"name": "steps", "type": "list", "required": False},
                {"name": "pitfalls", "type": "list", "required": False},
            ],
            storage_type=StorageType.PROCEDURAL,
            domain=TaskDomain.GENERAL,
        ),
        logic=Logic(
            read_template="Find skill matching: {query}",
            write_template="Skill is read-only (workflow reference)",
            query_fields=["skill_name", "keywords", "description"],
            response_template="Use skill: {name}. Steps: {steps}",
        ),
        instructions=Instructions(
            trigger_keywords=skill_data.get("trigger_words", [skill_name]),
            usage_examples=skill_data.get("examples", []),
            agent_guidance=skill_data.get("guidance", f"Use {skill_name} when triggered."),
            confidence_threshold=0.4,
            priority=50,
        ),
        evolution=Evolution(
            program_id=f"skill_{skill_name.replace('-', '_')[:16]}",
            created_at=skill_data.get("created_at", "2026-05-12T00:00:00"),
            fitness_score=0.5,  # 初始分数
            episode_count=0,
            success_count=0,
        ),
        quality=QualityGates(
            compile_status="passed",
            runtime_status="passed",
            logic_status="passed",
            quality_status="passed",
        ),
        source_system="skillclawn",
        source_file=f"skills/{skill_name}/SKILL.md",
        tags=["skill", skill_data.get("category", "general")],
    )


# ═══════════════════════════════════════════════════════════════════════════════════════
#  User Preference Program Template
# ═══════════════════════════════════════════════════════════════════════════════════════════════

def create_preference_program() -> MemoryProgram:
    """
    创建用户偏好记忆程序
    
    迁移自: 用户对话中的偏好表达
    """
    return MemoryProgram(
        program_id="preference_001",
        name="User Preference Memory",
        description="Stores user preferences and habits learned from interactions.",
        schema=Schema(
            name="preference",
            description="User preference record",
            fields=[
                {"name": "key", "type": "str", "required": True, "description": "Preference key"},
                {"name": "value", "type": "str", "required": True, "description": "Preference value"},
                {"name": "context", "type": "str", "required": False, "description": "When applies"},
                {"name": "confidence", "type": "float", "required": True},
                {"name": "learned_from", "type": "str", "required": False},
            ],
            storage_type=StorageType.STRUCTURED,
            domain=TaskDomain.GENERAL,
        ),
        logic=Logic(
            read_template="Find preference for: {key}",
            write_template="Learn preference: {key} = {value}",
            query_fields=["key", "context"],
            response_template="User prefers: {key} = {value}",
        ),
        instructions=Instructions(
            trigger_keywords=["记住", "记得", "偏好", "喜欢", "prefer", "remember"],
            usage_examples=[
                "User: '我更喜欢简洁的回复'",
                "Store: key=response_style, value=concise",
            ],
            agent_guidance="When user expresses a preference, store it in this memory.",
            confidence_threshold=0.3,
            priority=70,
        ),
        evolution=Evolution(
            program_id="preference_001",
            created_at="2026-05-12T00:00:00",
            fitness_score=0.8,
            episode_count=0,
            success_count=0,
        ),
        quality=QualityGates(
            compile_status="passed",
            runtime_status="passed",
            logic_status="passed",
            quality_status="passed",
        ),
        source_system="memory",
        source_file="memvid-memory",
        tags=["preference", "user-profile", "learning"],
    )


# ═══════════════════════════════════════════════════════════════════════════════════════
#  Session Context Program Template
# ═══════════════════════════════════════════════════════════════════════════════════════════════

def create_session_program() -> MemoryProgram:
    """
    创建会话上下文记忆程序
    
    用于跨会话记住当前项目/任务的上下文
    """
    return MemoryProgram(
        program_id="session_001",
        name="Session Context Memory",
        description="Stores current project context and task state across sessions.",
        schema=Schema(
            name="session_context",
            description="Current working context",
            fields=[
                {"name": "project_path", "type": "str", "required": False},
                {"name": "current_task", "type": "str", "required": False},
                {"name": "progress", "type": "str", "required": False},
                {"name": "next_steps", "type": "list", "required": False},
                {"name": "relevant_files", "type": "list", "required": False},
            ],
            storage_type=StorageType.TEMPORAL,
            domain=TaskDomain.GENERAL,
        ),
        logic=Logic(
            read_template="Get current session context",
            write_template="Update session: {field} = {value}",
            query_fields=["project", "task"],
            response_template="Currently working on: {current_task}. Progress: {progress}",
        ),
        instructions=Instructions(
            trigger_keywords=["当前项目", "现在做", "继续", "current", "working on"],
            usage_examples=[
                "User: '继续上次的工作'",
                "Read session context and resume",
            ],
            agent_guidance="Store current context when leaving a task unfinished. "
                          "Read context when user asks to continue.",
            confidence_threshold=0.4,
            priority=90,  # 高优先级
        ),
        evolution=Evolution(
            program_id="session_001",
            created_at="2026-05-12T00:00:00",
            fitness_score=0.9,
            episode_count=0,
            success_count=0,
        ),
        quality=QualityGates(
            compile_status="passed",
            runtime_status="passed",
            logic_status="passed",
            quality_status="passed",
        ),
        source_system="session",
        source_file="sessions/",
        tags=["session", "context", "continuity"],
    )


# ═══════════════════════════════════════════════════════════════════════════════════════
#  Export
# ═══════════════════════════════════════════════════════════════════════════════════════

__all__ = [
    "create_correction_program",
    "create_instinct_program",
    "create_skill_program",
    "create_preference_program",
    "create_session_program",
]
