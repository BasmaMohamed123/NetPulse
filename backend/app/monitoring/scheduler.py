
from apscheduler.schedulers.background import BackgroundScheduler

from app.db.database import SessionLocal
from app.monitoring.monitoring_service import monitor_all_devices


scheduler = BackgroundScheduler()


def run_monitoring():
    db = SessionLocal()

    try:
        results = monitor_all_devices(db)
        print("Monitoring Results:", results)

    except Exception as error:
        db.rollback()
        print("Monitoring Error:", error)

    finally:
        db.close()


def start_scheduler():
    if not scheduler.running:
        scheduler.add_job(
            run_monitoring,
            trigger="interval",
            seconds=30,
            id="network_monitoring",
            replace_existing=True,
            max_instances=1,
        )

        scheduler.start()
