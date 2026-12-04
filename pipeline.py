import subprocess
import time
from pathlib import Path

from python.convert_fits import run_generate_fits_pipeline
from python.logger import initialize_logger, logger

PROJECT_DIR = Path(".")
EXECUTABLE = PROJECT_DIR / "build" / "jupiter"


def run_pipeline():
    start = time.perf_counter()
    initialize_logger()
    _ = subprocess.run([str(EXECUTABLE)], check=True)

    run_generate_fits_pipeline()
    duration = time.perf_counter() - start
    logger.info("")
    logger.info(f"total duration of pipeline: {duration:.4f} seconds")


if __name__ == "__main__":
    run_pipeline()
