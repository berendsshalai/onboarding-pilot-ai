from __future__ import annotations

from config.settings import settings
from src.logger import setup_logging
from src.scheduler import RecruitmentMonitor


def main() -> None:
    logger = setup_logging(settings.log_dir)
    monitor = RecruitmentMonitor(settings, logger)
    monitor.run_forever()


if __name__ == "__main__":
    main()
