#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════════════════════════════════════════╗
║                    Hermes MSTAR Evolution Cron Job                                     ║
║  每天自动运行进化周期，记录结果到日志                                                 ║
╚══════════════════════════════════════════════════════════════════════════════════════════════════════╝
"""

import sys
import json
import logging
from datetime import datetime
from pathlib import Path

# Setup logging
LOG_FILE = Path.home() / ".hermes/logs/mstar_evolution.log"
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def run_evolution():
    """运行进化周期"""
    import sys
    sys.path.insert(0, str(Path.home() / ".hermes/mstar"))
    
    from evolution_scheduler import EvolutionScheduler
    from monitoring.snapshot_manager import get_snapshot_manager
    
    start_time = datetime.now()
    logger.info("=" * 60)
    logger.info("MSTAR Evolution Cycle Started")
    logger.info("=" * 60)
    
    try:
        # 创建快照
        sm = get_snapshot_manager()
        snap_before = sm.create_snapshot("Auto evolution - before")
        logger.info(f"Snapshot before: {snap_before.snapshot_id}")
        logger.info(f"Programs: {snap_before.program_count}, Avg fitness: {snap_before.avg_fitness:.1%}")
        
        # 运行进化周期
        es = EvolutionScheduler()
        cycle = es.run_cycle()
        
        # 记录结果
        logger.info(f"Cycle ID: {cycle.cycle_id}")
        logger.info(f"Generation: {cycle.generation}")
        logger.info(f"Evaluations: {cycle.evaluate_count}")
        logger.info(f"Mutations: {cycle.mutate_count}")
        logger.info(f"Quality pass: {cycle.quality_pass_count}/{cycle.mutate_count}")
        logger.info(f"Best fitness: {cycle.best_fitness:.1%}")
        
        if cycle.errors:
            logger.error(f"Errors: {cycle.errors}")
        else:
            logger.info("No errors ✅")
        
        # 创建快照
        snap_after = sm.create_snapshot("Auto evolution - after")
        logger.info(f"Snapshot after: {snap_after.snapshot_id}")
        logger.info(f"Programs: {snap_after.program_count}, Avg fitness: {snap_after.avg_fitness:.1%}")
        
        # 计算变化
        fitness_delta = snap_after.avg_fitness - snap_before.avg_fitness
        program_delta = snap_after.program_count - snap_before.program_count
        
        logger.info(f"Change: +{program_delta} programs, {fitness_delta:+.1%} fitness")
        
        duration = (datetime.now() - start_time).total_seconds()
        logger.info(f"Duration: {duration:.2f}s")
        logger.info("Evolution cycle completed successfully ✅")
        
        return {
            "success": True,
            "cycle_id": cycle.cycle_id,
            "mutations": cycle.mutate_count,
            "quality_pass": cycle.quality_pass_count,
            "fitness_delta": fitness_delta,
            "duration": duration,
        }
        
    except Exception as e:
        logger.error(f"Evolution failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return {
            "success": False,
            "error": str(e),
        }

if __name__ == "__main__":
    result = run_evolution()
    sys.exit(0 if result.get("success") else 1)
