import json
import os
import shutil
import time
import warnings
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import planetmapper
from astropy.io.fits.verify import VerifyWarning
from planetmapper.observation import Observation

from python.errors import FileProcessingError, PipelineError
from python.logger import initialize_logger, logger
from python.parsing import parse_png_dir
from python.sort_observations import labelObservations, sort_obskeys

First = True
params = []

warnings.filterwarnings("ignore", category=VerifyWarning)


def group_files_by_prefix(filenames):
    groups = defaultdict(list)

    for filename in filenames:
        prefix = filename[:15]
        groups[prefix].append(filename)

    return dict(groups)


def create_observation(input_file: Path, time: str) -> Observation:
    """
    Runs planetmapper on an input file and creates observation and removes unnecessary backplanes


    Parameters
    -----------------
    input_file: Path
    time: str
        - format: YYYY-MM-DDTHHMM

    Returns
    ------------------
    Planetmapper observation


    """
    observation = planetmapper.Observation(
        path=str(input_file), target="jupiter", utc=time
    )
    # print("1##########observation.backplanes=",list(observation.backplanes.keys()))

    del observation.backplanes["DOPPLER"]
    del observation.backplanes["LON-CENTRIC"]
    del observation.backplanes["LAT-CENTRIC"]
    del observation.backplanes["RA"]
    del observation.backplanes["DEC"]
    del observation.backplanes["KM-X"]
    del observation.backplanes["KM-Y"]
    del observation.backplanes["RING-RADIUS"]
    del observation.backplanes["RING-LON-GRAPHIC"]
    del observation.backplanes["RING-DISTANCE"]
    del observation.backplanes["LIMB-LON-GRAPHIC"]
    del observation.backplanes["LIMB-DISTANCE"]
    del observation.backplanes["RADIAL-VELOCITY"]
    del observation.backplanes["LOCAL-SOLAR-TIME"]
    del observation.backplanes["AZIMUTH"]
    del observation.backplanes["PHASE"]
    del observation.backplanes["LIMB-LAT-GRAPHIC"]
    del observation.backplanes["ANGULAR-X"]
    del observation.backplanes["ANGULAR-Y"]
    del observation.backplanes["PIXEL-X"]
    del observation.backplanes["PIXEL-Y"]
    del observation.backplanes["DISTANCE"]
    return observation


def add_metadata(observation: Observation, cmr_path: Path, meta_path: Path | None):
    """
    Parses camera settings and video processing metadata files and add metadata into header

    Parameters
    ------------------
    observation: Observation
    cmr_path: Path
    meta_path: Path

    Returns
    ------------------
    """
    stack_num = 0
    if meta_path:
        with open(meta_path, "r") as metadata_file:
            data = json.load(metadata_file)
            stack_num: int = data["stacked_frames"]
    else:
        logger.warning("failed to add some headers:" + str(meta_path) + " not found")

    with open(str(cmr_path), "r") as cf:
        for line in cf:
            pair = line.strip()

            if "iOptron" in pair:
                startIndex = pair.index("=")
                commaIndex = pair.find(",", startIndex)
                value1 = pair[startIndex + 4 : commaIndex]
                value2 = pair[pair.find("=", commaIndex) + 1 :]
                observation.append_to_header(
                    "SHRPCAP RA", formatType(value1), hierarch_keyword=False
                )
                observation.append_to_header(
                    "SHRPCAP Dec", formatType(value2), hierarch_keyword=False
                )

            elif "=" in pair:
                key = pair[: pair.index("=")]
                value = pair[pair.index("=") + 1 :]
                observation.append_to_header(
                    "SHRPCAP " + key, formatType(value), hierarch_keyword=False
                )
                if key == "Exposure" and stack_num:
                    print(value)
                    exposure_ms = 0
                    if not "ms" in value:
                        exposure_s = float(value.split("s")[0])
                        observation.header["Total_Exposure"] = (
                            str(stack_num * exposure_s) + "s"
                        )
                    else:
                        exposure_ms = float(value.split("ms")[0])
                        observation.header["Total_Exposure"] = (
                            str(stack_num * exposure_ms) + "ms"
                        )

    observation.header["NUMSTACK"] = stack_num


def convert_file_fits(
    png_path: Path,
    cmr_path: Path | None,
    output_path: Path,
    meta_path: Path | None,
    rotation: float | None,
) -> tuple[float, float, float, float] | Any:
    """
    Purpose
    --------------
    Creates mapped and unmapped fits files for each png and adds metadata into header

     Rotation is only calculated if it does not already exist ( for the first file). Position and radius of disc is calculated
     for each fits file, but rotation is the same for all observations for a single day

    Parameters
    ------------
    cmr_path: Path | None
        - path from root directory to CameraSettings file
    output_path: Path
            - path from root to folder to save fits file
    meta_path: Path | None
            - path from root directory to json file with video processing metadata
    rotation: float | None
            - rotation value for observation


    Returns
    -----------
    rotation value to orient jupiter in successive observations

    """
    fn = png_path.name
    time = fn[0:10] + "T" + fn[11:13] + ":" + fn[13:15]
    observation = create_observation(png_path, time)

    if not cmr_path:
        raise FileProcessingError("Camera settings not found")
    # observation.run_gui()
    observation.fit_disc_position()
    observation.fit_disc_radius()
    params: tuple[float, float, float, float] = observation.get_disc_params()

    if rotation is None:
        observation.run_gui()
        _, _, _, rotation = observation.get_disc_params()
        print(f"rotation: {rotation}")

    observation.set_disc_params(params[0], params[1], params[2], rotation)

    with open("auto_params.txt", "a") as f:
        f.write(str(output_path))
        f.write("\n")
        f.write(" ".join(map(str, params)))
        f.write("\n")

    add_metadata(observation, cmr_path, meta_path)

    output_path = output_path / "unprocessed_L1"
    os.makedirs(name=output_path, exist_ok=True)
    observation.save_observation(output_path / fn.replace(".png", ".fits"))
    observation.save_mapped_observation(output_path / fn.replace(".png", "map.fits"))
    return rotation


def formatType(value):
    """
    Converts string content to proper type
    Parameters:
    value (string): to be converted
    Returns: (float, int, or string)
    """
    if value.isdigit():
        return int(value)
    if value.replace(".", "", 1).isdigit() and value.count(".") == 1:
        return float(value)

    return value.strip()


def run_generate_fits_pipeline():
    """
    Creates mapped and unmapped fits files from png files for all observations in a single date and outputs them sorted by observations

    """
    initialize_logger()

    # parse configuration
    with open(file="config/config.json", mode="r") as config_json:
        config = json.load(config_json)
        date_string = config["date_string"]
        output_dir = Path(config["fits_output_dir"]) / date_string
        video_dir = Path(config["video_input_dir"]) / date_string  # pyright: ignore[reportAny]
        png_dir = Path(config["png_output_dir"]) / date_string
        observation_ordering = config["observation_ordering"]

        os.makedirs(output_dir, exist_ok=True)
        start = time.perf_counter()
        fail_count = 0
        success_count = 0
        logger.info("running processL1X on: " + str(png_dir))
        print("running processL1X on: " + str(png_dir))
        filenames = []

        # compile list of input camera metadata and png files

        for filename in os.listdir(png_dir):
            if os.path.isfile(os.path.join(png_dir, filename)):
                filenames.append(filename)
        for filename in os.listdir(video_dir):
            if os.path.isfile(os.path.join(video_dir, filename)) and filename.endswith(
                "CameraSettings.txt"
            ):
                filenames.append(filename)

        # group together all input files for a single video
        tuples = parse_png_dir(filenames)
        sorted_tuples = sorted(tuples.keys(), key=lambda x: x[0])

        # sort into observations
        obskey_map = labelObservations(
            sort_obskeys(observation_ordering, sorted_tuples)
        )["data"]
        rotation = None

        for obskey, obs_list in obskey_map.items():
            for obs in obs_list:
                obj = tuples[obs]

                camera_file = (
                    video_dir / obj["camera_settings"][0]
                    if len(obj["camera_settings"])
                    else None
                )

                json_file = png_dir / obj["json"][0]
                for file in obj["png"]:
                    try:
                        rotation = convert_file_fits(
                            png_path=png_dir / file,
                            cmr_path=camera_file,
                            output_path=output_dir / obskey,
                            meta_path=json_file,
                            rotation=rotation,
                        )
                        success_count += 1
                    except FileProcessingError as e:
                        logger.exception(
                            f"failed to convert {file} into unprocessed fits: {e}",
                            stacklevel=2,
                        )
                        raise (e)
                        fail_count += 1

        shutil.copy2("config/config.json", output_dir)
        duration: float = time.perf_counter() - start

        print(f"files processed: {success_count}")
        print(f"files failed: {fail_count}")
        print("wrote unprocessed L1 fits files to " + str(output_dir))
        print(f"Duration of processL1X: {duration:.4f} seconds")

        logger.info(f"files processed: {success_count}")
        logger.info(f"files failed: {fail_count}")
        logger.info("wrote unprocessed L1 fits files to " + str(output_dir))
        logger.info(f"Duration of processL1X: {duration:.4f} seconds")


if __name__ == "__main__":
    run_generate_fits_pipeline()
