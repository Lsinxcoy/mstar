"""
╔══════════════════════════════════════════════════════════════════════════════════════════════════════════════╗
║                          Hermes MSTAR: Task Classifier                              ║
║                                                                                  ║
║  任务分类器 - 识别用户请求类型，推荐专用 MemoryProgram                            ║
╚══════════════════════════════════════════════════════════════════════════════════════════════════════╝
"""

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any


class TaskType(Enum):
    """任务类型"""
    CODING = "coding"                     # 编程开发
    RESEARCH = "research"                 # 研究调研
    CREATIVE = "creative"                 # 创意创作
    ANALYSIS = "analysis"                 # 分析总结
    GENERAL = "general"                   # 通用问题
    WRITING = "writing"                   # 写作编辑
    PLANNING = "planning"                 # 规划计划
    DEBUGGING = "debugging"               # 调试排错
    REVIEW = "review"                     # 审查评审


@dataclass
class TaskProfile:
    """
    任务画像
    """
    task_type: TaskType                   # 任务类型
    confidence: float                     # 置信度 [0, 1]
    relevant_programs: list[str]          # 相关程序
    memory_hints: list[str]               # 记忆使用建议
    subtasks: list[str] = field(default_factory=list)  # 子任务
    complexity: str = "medium"             # 复杂度
    estimated_duration_minutes: int = 10 # 预计时长
    timestamp: str = ""
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()
    
    def to_dict(self) -> dict:
        return {
            "task_type": self.task_type.value,
            "confidence": self.confidence,
            "relevant_programs": self.relevant_programs,
            "memory_hints": self.memory_hints,
            "subtasks": self.subtasks,
            "complexity": self.complexity,
            "estimated_duration_minutes": self.estimated_duration_minutes,
            "timestamp": self.timestamp,
        }


# ═══════════════════════════════════════════════════════════════════════════════════════
# 任务类型关键词模式
# ═══════════════════════════════════════════════════════════════════════════════════════

TASK_PATTERNS: dict[TaskType, dict] = {
    TaskType.CODING: {
        "keywords": [
            "代码", "编程", "写程序", "开发", "函数", "类",
            "import", "def ", "class ", "function", "variable",
            "api", "endpoint", "database", "sql", "python",
            "bug", "error", "fix", "修复", "调试",
            "git", "commit", "branch", "merge",
        ],
        "weight": 1.5,
        "memory_type": "structured",
    },
    TaskType.RESEARCH: {
        "keywords": [
            "研究", "调研", "调查", "搜索", "查找",
            "最新", "动态", "趋势", "分析",
            "论文", "arxiv", "paper", "paper",
            "原理", "机制", "架构", "技术",
            "compare", "vs", "对比", "区别",
        ],
        "weight": 1.5,
        "memory_type": "semantic",
    },
    TaskType.CREATIVE: {
        "keywords": [
            "创作", "设计", "创意", "灵感",
            "图片", "生成", "视频", "音频",
            "音乐", "绘画", "艺术",
            "imagine", "create", "design", "art",
            "风格", "配色", "排版",
        ],
        "weight": 1.2,
        "memory_type": "creative",
    },
    TaskType.ANALYSIS: {
        "keywords": [
            "分析", "总结", "归纳", "提炼",
            "数据", "统计", "报告",
            "对比", "比较", "评估",
            "优点", "缺点", "优势", "劣势",
            "chart", "graph", "table", "metric",
        ],
        "weight": 1.3,
        "memory_type": "semantic",
    },
    TaskType.WRITING: {
        "keywords": [
            "写作", "写文章", "编辑", "修改",
            "文案", "内容", "脚本",
            "博客", "帖子", "回复",
            "write", "article", "blog", "post",
            "润色", "审校", "改写",
        ],
        "weight": 1.4,
        "memory_type": "text",
    },
    TaskType.PLANNING: {
        "keywords": [
            "计划", "规划", "方案",
            "步骤", "流程", " roadmap",
            "时间表", "里程碑",
            "plan", "roadmap", "schedule",
            "目标", "任务", "分解",
        ],
        "weight": 1.2,
        "memory_type": "temporal",
    },
    TaskType.DEBUGGING: {
        "keywords": [
            "调试", "排错", "错误",
            "bug", "issue", "problem",
            "崩溃", "异常", "失败",
            "stack", "traceback", "error",
            "为什么", "原因", "怎么回事",
        ],
        "weight": 1.6,
        "memory_type": "error_patterns",
    },
    TaskType.REVIEW: {
        "keywords": [
            "审查", "评审", "检查",
            "review", "audit", "check",
            "代码审查", "pr", "pull request",
            "质量", "规范", "标准",
        ],
        "weight": 1.3,
        "memory_type": "quality",
    },
}


# ═══════════════════════════════════════════════════════════════════════════════════════
# 任务分类器
# ═══════════════════════════════════════════════════════════════════════════════════════

class TaskClassifier:
    """
    任务分类器
    
    分析用户请求，识别任务类型，推荐相关程序
    """
    
    # 最小置信度阈值
    MIN_CONFIDENCE = 0.3
    
    def __init__(self, storage_dir: Path | str = None):
        if storage_dir is None:
            storage_dir = Path.home() / ".hermes/mstar/task_classifier"
        
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        self.history_file = self.storage_dir / "classification_history.jsonl"
        self.history_file.touch(exist_ok=True)
        
        self._load_training_data()
    
    def _load_training_data(self):
        """加载训练数据"""
        # 从历史中学习
        self._training_data: dict[str, list[str]] = {}
        
        if self.history_file.exists():
            try:
                with open(self.history_file, "r", encoding="utf-8") as f:
                    for line in f:
                        if line.strip():
                            entry = json.loads(line)
                            query = entry.get("query", "")
                            task_type = entry.get("task_type", "")
                            
                            if query and task_type:
                                if task_type not in self._training_data:
                                    self._training_data[task_type] = []
                                self._training_data[task_type].append(query)
            except Exception:
                pass
    
    def classify(self, query: str, context: str = "") -> TaskProfile:
        """
        分类任务
        
        Args:
            query: 用户请求
            context: 上下文（可选）
            
        Returns:
            TaskProfile
        """
        # 合并查询和上下文
        full_text = f"{context} {query}".lower()
        
        # 计算每个类型的得分
        scores: dict[TaskType, float] = {}
        
        for task_type, pattern in TASK_PATTERNS.items():
            score = 0.0
            matched_keywords = []
            
            for keyword in pattern["keywords"]:
                # 单词边界匹配
                if re.search(r'\b' + re.escape(keyword.lower()) + r'\b', full_text):
                    score += 1.0
                    matched_keywords.append(keyword)
            
            # 应用权重
            score *= pattern["weight"]
            
            # 计算置信度
            if matched_keywords:
                confidence = min(1.0, score / (len(pattern["keywords"]) * 0.3))
            else:
                confidence = 0.0
            
            scores[task_type] = confidence
        
        # 找出最高分
        if scores:
            best_type = max(scores.items(), key=lambda x: x[1])
            task_type = best_type[0]
            confidence = best_type[1]
        else:
            task_type = TaskType.GENERAL
            confidence = 0.5
        
        # 确定相关程序
        relevant_programs = self._find_relevant_programs(task_type, query)
        
        # 生成记忆提示
        memory_hints = self._generate_memory_hints(task_type, query)
        
        # 估计复杂度
        complexity = self._estimate_complexity(query)
        
        # 估计时长
        duration = self._estimate_duration(task_type, complexity)
        
        # 创建画像
        profile = TaskProfile(
            task_type=task_type,
            confidence=confidence,
            relevant_programs=relevant_programs,
            memory_hints=memory_hints,
            complexity=complexity,
            estimated_duration_minutes=duration,
        )
        
        # 保存历史
        self._save_classification(query, profile)
        
        return profile
    
    def _find_relevant_programs(self, task_type: TaskType, query: str) -> list[str]:
        """查找相关程序"""
        relevant = []
        
        # 加载现有程序
        programs_dir = Path.home() / ".hermes/mstar/registry/programs"
        
        if not programs_dir.exists():
            return relevant
        
        # 根据任务类型匹配
        for program_file in programs_dir.glob("*.json"):
            try:
                program = json.loads(program_file.read_text())
                
                # 检查领域
                domain = program.get("schema", {}).get("domain", "general")
                program_id = program.get("program_id", "")
                
                # 匹配逻辑
                if task_type == TaskType.CODING and domain in ["coding", "dev", "system"]:
                    relevant.append(program_id)
                elif task_type == TaskType.RESEARCH and domain in ["research", "knowledge"]:
                    relevant.append(program_id)
                elif task_type == TaskType.CREATIVE and domain in ["creative"]:
                    relevant.append(program_id)
                elif task_type == TaskType.ANALYSIS and domain in ["analysis"]:
                    relevant.append(program_id)
                elif task_type == TaskType.WRITING and domain in ["writing"]:
                    relevant.append(program_id)
                elif task_type == TaskType.DEBUGGING and "debug" in program_id.lower():
                    relevant.append(program_id)
                
                # 检查关键词匹配
                keywords = program.get("instructions", {}).get("trigger_keywords", [])
                for keyword in keywords:
                    if keyword.lower() in query.lower():
                        if program_id not in relevant:
                            relevant.append(program_id)
                        break
                        
            except Exception:
                continue
        
        # 限制数量
        return relevant[:10]
    
    def _generate_memory_hints(self, task_type: TaskType, query: str) -> list[str]:
        """生成记忆使用提示"""
        hints = []
        
        if task_type == TaskType.CODING:
            hints = [
                "使用代码上下文记忆",
                "检索相关的代码片段和模式",
                "调用 debugging_program 处理错误",
            ]
        elif task_type == TaskType.RESEARCH:
            hints = [
                "检索相关论文和资料",
                "使用概念关联记忆",
                "追踪信息来源",
            ]
        elif task_type == TaskType.CREATIVE:
            hints = [
                "检索风格偏好记忆",
                "使用参考资料库",
                "记录创作迭代历史",
            ]
        elif task_type == TaskType.ANALYSIS:
            hints = [
                "检索数据分析洞察",
                "使用指标追踪记忆",
                "综合多个信息源",
            ]
        elif task_type == TaskType.WRITING:
            hints = [
                "使用写作风格记忆",
                "检索同类文章参考",
                "应用审校规则",
            ]
        elif task_type == TaskType.GENERAL:
            hints = [
                "使用用户偏好记忆",
                "检索对话摘要",
            ]
        
        return hints
    
    def _estimate_complexity(self, query: str) -> str:
        """估计复杂度"""
        # 简单启发式
        indicators = {
            "high": ["详细", "完整", "全面", "深入", "复杂", "多个", "全面分析"],
            "low": ["简单", "快速", "简要", "一个", "基础"],
        }
        
        text = query.lower()
        
        high_count = sum(1 for w in indicators["high"] if w in text)
        low_count = sum(1 for w in indicators["low"] if w in text)
        
        if high_count > low_count:
            return "high"
        elif low_count > high_count:
            return "low"
        else:
            return "medium"
    
    def _estimate_duration(self, task_type: TaskType, complexity: str) -> int:
        """估计任务时长（分钟）"""
        base = {
            TaskType.CODING: 20,
            TaskType.RESEARCH: 30,
            TaskType.CREATIVE: 15,
            TaskType.ANALYSIS: 15,
            TaskType.WRITING: 15,
            TaskType.GENERAL: 5,
            TaskType.PLANNING: 10,
            TaskType.DEBUGGING: 20,
            TaskType.REVIEW: 15,
        }
        
        multiplier = {
            "low": 0.5,
            "medium": 1.0,
            "high": 2.0,
        }
        
        return int(base.get(task_type, 10) * multiplier.get(complexity, 1.0))
    
    def _save_classification(self, query: str, profile: TaskProfile):
        """保存分类历史"""
        entry = {
            "query": query[:200],
            "task_type": profile.task_type.value,
            "confidence": profile.confidence,
            "relevant_programs": profile.relevant_programs,
            "timestamp": profile.timestamp,
        }
        
        with open(self.history_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        
        # 更新训练数据
        task_type = profile.task_type.value
        if task_type not in self._training_data:
            self._training_data[task_type] = []
        self._training_data[task_type].append(query)
    
    def get_classification_stats(self) -> dict:
        """获取分类统计"""
        stats = {
            "total": 0,
            "by_type": {},
        }
        
        if self.history_file.exists():
            with open(self.history_file, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        stats["total"] += 1
                        entry = json.loads(line)
                        tt = entry.get("task_type", "unknown")
                        stats["by_type"][tt] = stats["by_type"].get(tt, 0) + 1
        
        return stats
    
    def batch_classify(self, queries: list[str]) -> list[TaskProfile]:
        """批量分类"""
        return [self.classify(q) for q in queries]


# ═══════════════════════════════════════════════════════════════════════════════════════
# Module-level convenience
# ═══════════════════════════════════════════════════════════════════════════════════════

_classifier: TaskClassifier | None = None


def get_classifier() -> TaskClassifier:
    """获取默认分类器"""
    global _classifier
    if _classifier is None:
        _classifier = TaskClassifier()
    return _classifier


def classify_task(query: str, context: str = "") -> TaskProfile:
    """快捷分类函数"""
    return get_classifier().classify(query, context)


__all__ = [
    "TaskClassifier",
    "TaskType",
    "TaskProfile",
    "get_classifier",
    "classify_task",
]
