"""
scheduler.py — APScheduler cron that runs all spiders on a schedule.
Runs as a standalone process: python scraper/scheduler.py
"""

import subprocess
import logging
from datetime import datetime
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("scheduler")

SPIDERS = ["zara", "nike", "hm", "adidas", "asos"]

# How often to run each spider (cron expressions)
SCHEDULES = {
    "zara":   "0 2 * * *",   # Daily at 2:00 AM
    "nike":   "0 3 * * *",   # Daily at 3:00 AM
    "hm":     "0 4 * * *",   # Daily at 4:00 AM
    "adidas": "0 5 * * *",   # Daily at 5:00 AM
    "asos":   "0 6 * * *",   # Daily at 6:00 AM
}

# After each scrape cycle, retrain the ML model
ML_RETRAIN_SCHEDULE = "0 8 * * 1"   # Every Monday at 8:00 AM


def run_spider(spider_name: str):
    logger.info(f"Starting spider: {spider_name}")
    start = datetime.utcnow()
    try:
        result = subprocess.run(
            ["scrapy", "crawl", spider_name,
             "-s", "CLOSESPIDER_ITEMCOUNT=2000",   # cap per run
             "-s", "LOG_LEVEL=WARNING"],
            capture_output=True,
            text=True,
            timeout=3600,   # 1 hour max per spider
            cwd="/app",
        )
        elapsed = (datetime.utcnow() - start).seconds
        if result.returncode == 0:
            logger.info(f"[{spider_name}] Completed in {elapsed}s")
        else:
            logger.error(f"[{spider_name}] Failed:\n{result.stderr[-500:]}")
    except subprocess.TimeoutExpired:
        logger.error(f"[{spider_name}] Timed out after 1 hour")
    except Exception as e:
        logger.error(f"[{spider_name}] Exception: {e}")


def retrain_ml():
    logger.info("Starting ML model retraining...")
    try:
        result = subprocess.run(
            ["python", "ml/src/train.py"],
            capture_output=True,
            text=True,
            timeout=3600,
            cwd="/app",
        )
        if result.returncode == 0:
            logger.info("ML retraining complete")
            logger.info(result.stdout[-500:])
        else:
            logger.error(f"ML retraining failed:\n{result.stderr[-500:]}")
    except Exception as e:
        logger.error(f"ML retraining exception: {e}")


def build_scheduler() -> BlockingScheduler:
    sched = BlockingScheduler(timezone="Asia/Kolkata")

    for spider_name, cron_expr in SCHEDULES.items():
        parts = cron_expr.split()
        trigger = CronTrigger(
            minute=parts[0],
            hour=parts[1],
            day=parts[2],
            month=parts[3],
            day_of_week=parts[4],
        )
        sched.add_job(
            run_spider,
            trigger=trigger,
            args=[spider_name],
            id=f"spider_{spider_name}",
            name=f"Scrape {spider_name}",
            misfire_grace_time=600,
        )
        logger.info(f"Scheduled {spider_name}: {cron_expr}")

    # ML retraining job
    ml_parts = ML_RETRAIN_SCHEDULE.split()
    sched.add_job(
        retrain_ml,
        trigger=CronTrigger(
            minute=ml_parts[0], hour=ml_parts[1],
            day=ml_parts[2], month=ml_parts[3], day_of_week=ml_parts[4],
        ),
        id="ml_retrain",
        name="ML Model Retrain",
        misfire_grace_time=1800,
    )
    logger.info(f"Scheduled ML retrain: {ML_RETRAIN_SCHEDULE}")

    return sched


if __name__ == "__main__":
    logger.info("Smart Outfit Scraper Scheduler starting...")
    sched = build_scheduler()
    try:
        sched.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped")
