import json
import logging

logger = logging.getLogger("pipeline")


def initialize_logger() -> None:
    log_file = "results/LogFile.txt"
    with open(file="config/config.json", mode="r") as config_json:
        config = json.load(config_json)
        log_file = config["log_file"]

    logger.setLevel(logging.INFO)
    # log_file_s = output_dir + "/LogFile.txt"
    with open(log_file, "a") as _:
        pass

    handler = logging.FileHandler(log_file, mode="a")

    handler.setLevel(logging.INFO)

    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s - %(filename)s:%(lineno)d | %(levelname)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )
    logger.addHandler(handler)
    logger.info("")
    logger.info("")


def log_error(message, verbose=False):
    logger.error(message)
    if verbose:
        print(f"error: {message}")


def log_warning(message, verbose=False):
    logger.warning(message)
    if verbose:
        print(f"warning: {message}")
