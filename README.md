# MSTAR - Memory System with Task-based Memory Architecture

<div align="center">

![Version](https://img.shields.io/badge/version-1.0.0-blue)
![Python](https://img.shields.io/badge/python-3.10+-green)
![License](https://img.shields.io/badge/license-MIT-orange)
![arXiv](https://img.shields.io/badge/arXiv-2604.11811-red)

**MSTAR**: 基于 MSTAR 论文的自我进化 AI 记忆系统

*基于 Karpathy's MSTAR 架构的自我进化记忆框架*

</div>

---

## 特性

- **🎯 任务专用化**: 自动识别任务类型，智能路由到最佳记忆程序
- **🧬 自我进化**: 基于适应度的程序变异与淘汰机制
- **📊 健康监控**: 实时系统健康检查与趋势分析
- **🔄 自动快照**: 支持版本回滚与历史追溯
- **⚡ 轻量级**: 纯 Python 实现，无外部依赖

---

## 架构

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Hermes MSTAR Architecture                            │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌──────────────────────────────────────────────────────────────────┐    │
│   │                    Execution Layer                                │    │
│   │   User Request → Task Classifier → Memory Router → Execution     │    │
│   └──────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│                                    ▼                                        │
│   ┌──────────────────────────────────────────────────────────────────┐    │
│   │                    Observation Layer                              │    │
│   │   • Task Episodes    • User Feedback    • Performance Metrics   │    │
│   └──────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│                                    ▼                                        │
│   ┌──────────────────────────────────────────────────────────────────┐    │
│   │                    Learning Layer                                │    │
│   │                                                                   │    │
│   │   ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌───────────┐ │    │
│   │   │ Transfer   │  │  Active   │  │  Forgetting│  │  Trend    │ │    │
│   │   │ Learning   │  │  Learning │  │  Mechanism │  │  Analysis │ │    │
│   │   └────────────┘  └────────────┘  └────────────┘  └───────────┘ │    │
│   └──────────────────────────────────────────────────────────────────┘    │
│                                    │                                        │
│                                    ▼                                        │
│   ┌──────────────────────────────────────────────────────────────────┐    │
│   │                    Evolution Layer                               │    │
│   │                                                                   │    │
│   │   ┌─────────┐  ┌──────────┐  ┌─────────┐  ┌──────────────┐       │    │
│   │   │Evaluate │→ │Quality   │→ │Reflect  │→ │   Mutate     │       │    │
│   │   │         │  │  Gates   │  │         │  │  & Evolve    │       │    │
│   │   └─────────┘  └──────────┘  └─────────┘  └──────────────┘       │    │
│   └──────────────────────────────────────────────────────────────────┘    │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 安装

```bash
# 克隆仓库
git clone https://github.com/Lsinxcoy/mstar.git
cd mstar

# 安装依赖
pip install -r requirements.txt
```

---

## 快速开始

### Python API

```python
import sys
sys.path.insert(0, '/path/to/mstar')

from task_classifier import TaskClassifier
from memory_router import MemoryRouter
from evolution_scheduler import EvolutionScheduler

# 任务分类
tc = TaskClassifier()
profile = tc.classify("帮我写一段Python代码")
print(f"Task type: {profile.task_type.value}")

# 运行进化周期
es = EvolutionScheduler()
cycle = es.run_cycle()
print(f"Mutations: {cycle.mutate_count}")
```

### CLI 工具

```bash
# 查看状态
python mstar_cli.py status

# 健康检查
python mstar_cli.py health

# 运行进化
python mstar_cli.py evolve

# 查询记忆程序
python mstar_cli.py query "coding"

# 任务分类
python mstar_cli.py classify "帮我写PPT"
```

### 监控面板

```bash
# 交互式监控
python mstar_monitor.py

# 单次输出
python mstar_monitor.py --once
```

---

## 核心模块

| 模块 | 描述 |
|------|------|
| `memory_program.py` | MemoryProgram Protocol 定义 |
| `task_classifier/` | 9 种任务类型自动识别 |
| `memory_router/` | 任务 → 记忆程序智能路由 |
| `evaluator/` | 任务表现评估 + 质量门禁 |
| `reflector/` | LLM 驱动失败分析 |
| `mutator/` | 11 种程序变异类型 |
| `population_manager/` | 程序池管理 + 选择策略 |
| `forgetting/` | 低价值程序自动淘汰 |
| `transfer_learning/` | 跨任务知识迁移 |
| `monitoring/` | 健康检查 + 快照管理 |

---

## 配置

### Cron Jobs

```bash
# 每日自动进化 (每天 9:00)
0 9 * * * python3 /path/to/mstar_evolution_cron.py

# 每周验证
0 9 * * 1 python3 /path/to/verify_evolution_value.py
```

---

## 基于论文

MSTAR 基于 [MSTAR: Self-Evolving Memory System](https://arxiv.org/abs/2604.11811) 论文实现。

核心思想：
- 专门化记忆架构 > 通用化
- 基于适应度的进化程序选择
- 任务感知的记忆路由

---

## 目录结构

```
mstar/
├── __init__.py                    # 模块入口
├── memory_program.py              # MemoryProgram Protocol
├── population_manager.py          # 程序池管理
├── evolution_scheduler.py         # 进化调度器
├── dynamic_memory_switcher.py    # 动态记忆切换
│
├── evaluator/                     # 评估器 + 质量门禁
├── reflector/                     # 反思器
├── mutator/                       # 变异器
├── task_classifier/              # 任务分类器
├── memory_router/                 # 记忆路由器
├── registry/                      # 程序注册表
├── programs/                      # 程序模板
├── migration/                     # 迁移工具
├── monitoring/                    # 监控模块
├── transfer_learning/             # 迁移学习
├── active_learning/               # 主动学习
├── forgetting/                    # 遗忘机制
└── trend_analysis/               # 趋势分析
```

---

## 许可证

MIT License - 详见 [LICENSE](LICENSE) 文件

---

## 作者

**Lsinxcoy** - [GitHub](https://github.com/Lsinxcoy)

---

<div align="center">

*"专门化记忆 > 通用化"*

</div>
