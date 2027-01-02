import platform
import subprocess
import time
from pathlib import Path

from python.convert_fits import run_generate_fits_pipeline
from python.errors import FileProcessingError, PipelineError
from python.logger import initialize_logger, logger
from python.process_L1Y import run_process_l1y_pipeline

PROJECT_DIR = Path(".")
system = platform.system()

if system == "Windows":
    EXECUTABLE = PROJECT_DIR / "bin" / "windows" / "jupiter.exe"
if system == "Linux":
    EXECUTABLE = PROJECT_DIR / "bin" / "linux" / "jupiter"
else:
    raise RuntimeError(f"unsupported platfor: {system}")


def run_pipeline():
    start = time.perf_counter()
    initialize_logger()

    result = subprocess.run([str(EXECUTABLE)], check=True)

    if result.returncode != 0:
        raise PipelineError(
            f"Executable failed with exit code: {result.returncode} and error output: {result.stderr}"
        )
        logger.info("video processing failed, exiting pipeline")
        return

    run_generate_fits_pipeline()
    run_process_l1y_pipeline()
    duration = time.perf_counter() - start
    logger.info("")
    logger.info(f"total duration of pipeline: {duration:.4f} seconds")


if __name__ == "__main__":
    run_pipeline()
