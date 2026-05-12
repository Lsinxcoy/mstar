"""
╔══════════════════════════════════════════════════════════════════════════════════════════════════════════════╗
║                          Hermes MSTAR: 专用程序模板                                 ║
║                                                                                  ║
║  针对不同任务类型的专用 MemoryProgram 模板                                       ║
╚══════════════════════════════════════════════════════════════════════════════════════════════════════════════╝
"""

from datetime import datetime


def create_task_specific_program(
    task_type: str,
    program_id: str,
    name: str,
    description: str,
) -> dict:
    """
    创建任务专用程序
    
    Args:
        task_type: 任务类型 (coding/research/creative/...)
        program_id: 程序 ID
        name: 程序名称
        description: 描述
        
    Returns:
        MemoryProgram JSON
    """
    timestamp = datetime.now().isoformat()
    
    # 根据任务类型配置
    configs = {
        "coding": {
            "domain": "coding",
            "storage_type": "structured",
            "keywords": ["代码", "编程", "开发", "函数", "调试"],
            "read_template": "检索相关代码片段、API 文档、错误模式",
            "write_template": "保存代码片段、错误案例、解决方案",
            "memory_hints": [
                "检索相似代码片段",
                "查找相关 API 用法",
                "匹配已知错误模式",
            ],
        },
        "research": {
            "domain": "research",
            "storage_type": "semantic",
            "keywords": ["研究", "调研", "论文", "分析", "查找"],
            "read_template": "检索相关论文摘要、技术原理、信息来源",
            "write_template": "保存论文笔记、概念关联、信源追踪",
            "memory_hints": [
                "检索相关论文和资料",
                "查找技术原理说明",
                "追踪信息来源",
            ],
        },
        "creative": {
            "domain": "creative",
            "storage_type": "creative",
            "keywords": ["创作", "设计", "灵感", "风格", "创意"],
            "read_template": "检索风格偏好、参考资料、创作历史",
            "write_template": "保存风格样本、灵感来源、迭代记录",
            "memory_hints": [
                "检索风格偏好",
                "查找参考资料",
                "回顾创作历史",
            ],
        },
        "analysis": {
            "domain": "analysis",
            "storage_type": "semantic",
            "keywords": ["分析", "总结", "对比", "评估", "数据"],
            "read_template": "检索数据分析洞察、指标对比、历史报告",
            "write_template": "保存分析结论、指标数据、综合摘要",
            "memory_hints": [
                "检索数据分析",
                "对比历史指标",
                "综合多个来源",
            ],
        },
        "writing": {
            "domain": "writing",
            "storage_type": "text",
            "keywords": ["写作", "写文章", "编辑", "文案", "内容"],
            "read_template": "检索写作风格、同类文章、审校规则",
            "write_template": "保存文章草稿、修改历史、审校反馈",
            "memory_hints": [
                "检索写作风格",
                "查找同类参考",
                "应用审校规则",
            ],
        },
        "debugging": {
            "domain": "debugging",
            "storage_type": "error_patterns",
            "keywords": ["调试", "错误", "bug", "崩溃", "问题"],
            "read_template": "检索错误模式、已知问题、解决方案",
            "write_template": "保存错误案例、调试步骤、根因分析",
            "memory_hints": [
                "匹配错误模式",
                "查找已知问题",
                "回顾调试历史",
            ],
        },
    }
    
    config = configs.get(task_type, configs["writing"])
    
    program = {
        "program_id": program_id,
        "name": name,
        "description": description,
        "source_system": "task_specific",
        "status": "active",
        
        "schema": {
            "name": f"{task_type}_memory",
            "storage_type": config["storage_type"],
            "domain": config["domain"],
            "version": "1.0",
        },
        
        "logic": {
            "read_template": config["read_template"],
            "write_template": config["write_template"],
            "query_fields": ["task_type", "keywords", "context"],
            "preconditions": [],
            "postconditions": [],
            "response_template": "{content}",
        },
        
        "instructions": {
            "trigger_keywords": config["keywords"],
            "priority": 80,
            "confidence_threshold": 0.3,
            "agent_guidance": "使用任务专用记忆优化任务执行",
            "memory_hints": config["memory_hints"],
        },
        
        "evolution": {
            "program_id": program_id,
            "version": 1,
            "parent_id": None,
            "root_id": program_id,
            "created_at": timestamp,
            "updated_at": timestamp,
            "fitness_score": 0.5,
            "episode_count": 0,
            "success_count": 0,
            "mutation_count": 0,
            "last_mutation": None,
            "lineage": [],
        },
        
        "tags": [task_type, "task_specific", "mstar"],
        
        "metadata": {
            "task_type": task_type,
            "is_specialized": True,
            "created_by": "mstar_task_templates",
            "mstar_phase": 3,
        },
    }
    
    return program


# 预定义的专用程序
TASK_SPECIFIC_PROGRAMS = [
    # Coding
    create_task_specific_program(
        "coding", "task_coding_default",
        "编程开发助手",
        "专门处理编程、代码、API 等开发相关任务"
    ),
    
    # Research
    create_task_specific_program(
        "research", "task_research_default",
        "研究调研助手",
        "专门处理论文、技术原理、信息调研等研究任务"
    ),
    
    # Creative
    create_task_specific_program(
        "creative", "task_creative_default",
        "创意创作助手",
        "专门处理设计、灵感、艺术等创意任务"
    ),
    
    # Analysis
    create_task_specific_program(
        "analysis", "task_analysis_default",
        "分析总结助手",
        "专门处理数据分析、对比评估、总结报告等任务"
    ),
    
    # Writing
    create_task_specific_program(
        "writing", "task_writing_default",
        "写作编辑助手",
        "专门处理文章写作、文案编辑、审校修改等任务"
    ),
    
    # Debugging
    create_task_specific_program(
        "debugging", "task_debugging_default",
        "调试排错助手",
        "专门处理错误调试、问题排查、bug 修复等任务"
    ),
]


__all__ = [
    "create_task_specific_program",
    "TASK_SPECIFIC_PROGRAMS",
]
