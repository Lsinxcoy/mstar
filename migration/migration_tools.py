"""
╔══════════════════════════════════════════════════════════════════════════════════════════════════════╗
║                          Hermes MSTAR: 迁移工具                                    ║
║                                                                                  ║
║  将现有系统迁移到 MemoryProgram 格式                                              ║
╚══════════════════════════════════════════════════════════════════════════════════════════════╝
"""

import json
import re
from pathlib import Path
from typing import Any

from memory_program import MemoryProgram, TaskDomain
from registry.schema_registry import SchemaRegistry, get_registry
from programs.templates import (
    create_correction_program,
    create_instinct_program,
    create_skill_program,
    create_preference_program,
    create_session_program,
)


class MigrationTool:
    """
    迁移工具
    
    将现有的 Hermes 系统迁移到 MSTAR MemoryProgram 格式
    """
    
    def __init__(self, registry: SchemaRegistry | None = None):
        self.registry = registry or get_registry()
        self.migration_log: list[dict] = []
    
    def migrate_all(self) -> dict:
        """
        执行全部迁移
        
        Returns:
            dict: 迁移报告
        """
        report = {
            "corrections": {"attempted": 0, "success": 0, "errors": []},
            "instincts": {"attempted": 0, "success": 0, "errors": []},
            "skills": {"attempted": 0, "success": 0, "errors": []},
            "new_programs": {"created": 0},
        }
        
        # 迁移 Self-Improving corrections
        result = self.migrate_corrections()
        report["corrections"] = result
        
        # 迁移 Homunculus instincts
        result = self.migrate_instincts()
        report["instincts"] = result
        
        # 迁移 Skills
        result = self.migrate_skills()
        report["skills"] = result
        
        # 创建新的基础程序
        self._create_default_programs()
        report["new_programs"]["created"] = 3
        
        return report
    
    def migrate_corrections(self) -> dict:
        """
        迁移 Self-Improving corrections.md
        
        Returns:
            dict: 迁移结果
        """
        result = {"attempted": 0, "success": 0, "errors": []}
        
        corrections_file = Path.home() / ".hermes/self-improving/corrections.md"
        if not corrections_file.exists():
            result["errors"].append("corrections.md not found")
            return result
        
        # 解析 corrections.md
        lines = corrections_file.read_text(encoding="utf-8").split("\n")
        
        # 创建 correction program
        correction_program = create_correction_program()
        
        # 从现有纠正中提取 fitness 信息
        for line in lines:
            if line.startswith("| 2026-") and "Deprecated" not in line:
                result["attempted"] += 1
                
                # 解析行
                parts = [p.strip() for p in line.split("|")[1:-1]]
                if len(parts) >= 12:
                    trigger_count = int(parts[8]) if parts[8].isdigit() else 0
                    success_count = int(parts[9]) if parts[9].strip().isdigit() else 0
                    
                    if trigger_count > 0:
                        result["success"] += 1
        
        # 注册 correction program
        self.registry.register(correction_program, overwrite=True)
        
        self.migration_log.append({
            "type": "corrections",
            "result": result,
        })
        
        return result
    
    def migrate_instincts(self) -> dict:
        """
        迁移 Homunculus instincts
        
        Returns:
            dict: 迁移结果
        """
        result = {"attempted": 0, "success": 0, "errors": []}
        
        instincts_dir = Path.home() / ".hermes/homunculus/instincts"
        if not instincts_dir.exists():
            result["errors"].append("instincts directory not found")
            return result
        
        # 遍历所有本能
        for category in ["personal", "inherited"]:
            category_dir = instincts_dir / category
            if not category_dir.exists():
                continue
            
            for instinct_file in category_dir.glob("*.json"):
                result["attempted"] += 1
                
                try:
                    instinct_data = json.loads(instinct_file.read_text(encoding="utf-8"))
                    
                    # 创建本能 program
                    instinct_program = create_instinct_program(
                        instinct_file.stem,
                        instinct_data
                    )
                    
                    # 从 triggers 文件获取触发统计
                    triggers_file = instincts_dir.parent / "instinct_triggers.jsonl"
                    if triggers_file.exists():
                        trigger_count = 0
                        for line in triggers_file.read_text().split("\n"):
                            if instinct_file.stem in line:
                                trigger_count += 1
                        
                        instinct_program.evolution.episode_count = trigger_count
                    
                    self.registry.register(instinct_program)
                    result["success"] += 1
                    
                except Exception as e:
                    result["errors"].append(f"{instinct_file.name}: {str(e)}")
        
        self.migration_log.append({
            "type": "instincts",
            "result": result,
        })
        
        return result
    
    def migrate_skills(self, limit: int = 50) -> dict:
        """
        迁移 Skills
        
        Args:
            limit: 最多迁移数量
            
        Returns:
            dict: 迁移结果
        """
        result = {"attempted": 0, "success": 0, "errors": []}
        
        skills_dir = Path.home() / ".hermes/skills"
        if not skills_dir.exists():
            result["errors"].append("skills directory not found")
            return result
        
        # 遍历 skills
        count = 0
        for skill_dir in skills_dir.rglob("SKILL.md"):
            if count >= limit:
                break
            
            result["attempted"] += 1
            
            try:
                skill_name = skill_dir.parent.name
                skill_data = self._parse_skill(skill_dir)
                
                if skill_data:
                    skill_program = create_skill_program(skill_name, skill_data)
                    self.registry.register(skill_program)
                    result["success"] += 1
                
                count += 1
                
            except Exception as e:
                result["errors"].append(f"{skill_dir.parent.name}: {str(e)}")
        
        self.migration_log.append({
            "type": "skills",
            "result": result,
        })
        
        return result
    
    def _parse_skill(self, skill_file: Path) -> dict | None:
        """解析 SKILL.md 文件"""
        content = skill_file.read_text(encoding="utf-8")
        
        # 提取 frontmatter
        frontmatter_match = re.match(r"^---\n(.*?)\n---", content, re.DOTALL)
        if not frontmatter_match:
            return None
        
        # 解析 YAML
        frontmatter_text = frontmatter_match.group(1)
        skill_data = {}
        
        for line in frontmatter_text.split("\n"):
            if ":" in line:
                key, value = line.split(":", 1)
                skill_data[key.strip()] = value.strip()
        
        # 提取描述 (第一段非 frontmatter 文字)
        rest = content[frontmatter_match.end():].strip()
        first_para = rest.split("\n\n")[0].strip()
        if first_para and not first_para.startswith("#"):
            skill_data["description"] = first_para[:200]
        
        # 设置分类
        category = skill_file.parent.parent.name
        skill_data["category"] = category
        
        return skill_data
    
    def _create_default_programs(self):
        """创建默认程序"""
        # User Preference
        pref_program = create_preference_program()
        self.registry.register(pref_program, overwrite=True)
        
        # Session Context
        session_program = create_session_program()
        self.registry.register(session_program, overwrite=True)
    
    def get_migration_report(self) -> str:
        """获取迁移报告"""
        lines = ["Migration Report", "=" * 50, ""]
        
        for log in self.migration_log:
            lines.append(f"Type: {log['type']}")
            lines.append(f"  Attempted: {log['result']['attempted']}")
            lines.append(f"  Success: {log['result']['success']}")
            if log['result']['errors']:
                lines.append(f"  Errors: {len(log['result']['errors'])}")
                for err in log['result']['errors'][:5]:
                    lines.append(f"    - {err}")
            lines.append("")
        
        lines.append("Registry Stats:")
        stats = self.registry.get_stats()
        for key, value in stats.items():
            lines.append(f"  {key}: {value}")
        
        return "\n".join(lines)


def run_migration() -> dict:
    """
    运行迁移
    
    Returns:
        dict: 迁移报告
    """
    print("Starting MSTAR migration...")
    print()
    
    tool = MigrationTool()
    report = tool.migrate_all()
    
    print(tool.get_migration_report())
    
    return report


if __name__ == "__main__":
    run_migration()
