import json
import os
import pathlib as pathlib
import time
import warnings
from contextlib import contextmanager
from pathlib import Path

from astropy.io import fits
from astropy.io.fits.hdu.image import ImageHDU

import python.cloud_pressure as cp
import python.process_L1Y_helpers as hp
from python.errors import FileProcessingError, PipelineError
from python.logger import initialize_logger, logger


def save_l12_rgb_fits(input_path: Path, output_path: Path):
    """
    Creates L1 and L2 files for RGB fits from unprocessed L1. L1 files are the same as unprocessed,
    L2 files have normalized brightness

    Parameters
    ---------------
    input_path: Path
        - path to unprocessed l1 file from root
    output_path: Path
        - path to directory with L1/L2 folders to save outputs

    Returns
    ---------------
    None
    """
    file = input_path.name
    hdul = fits.open(input_path)
    fnout = file[:32] + "_L1Map.fits"
    hdul.writeto(output_path + "/L1/" + fnout, overwrite=True)
    fnout = file[:26] + "Map_L2T" + file[26:29] + ".fits"
    hdul[0].data = hp.normalizeBrightness(hdul[0], hdul[4])
    hdul.writeto(output_path + "/L2/" + fnout, overwrite=True)
    hdul.close()


def create_l1_sci_fits(p1: Path, p2: Path):
    """
    Creates averaged L1 fits file from pair of filter observations in sequence

    Parameters
    ----------
    p1: path
        - path to unprocessed fits file for first file in pair
    p2: path
            - path to unprocessed fits file for fsecond file in pair

    Returns
    --------
    HDUList for fits with averaged data
    """
    hdul1 = fits.open(p1)
    hdul2 = fits.open(p2)

    hdu = fits.PrimaryHDU(hp.avgData(0, hdul1, hdul2))

    lonArr = fits.ImageHDU(hdul1[1].data)
    latArr = fits.ImageHDU(hdul2[2].data)

    incidenceArr: ImageHDU = fits.ImageHDU(hp.avgData(3, hdul1, hdul2))
    emissionArr = fits.ImageHDU(hp.avgData(4, hdul1, hdul2))
    # average radiance

    # populates header
    hdul = fits.HDUList([hdu, lonArr, latArr, incidenceArr, emissionArr])
    hdr1, hdr2 = hdul1[0].header, hdul2[0].header
    hdul[0].header = hdul1[0].header.copy()
    hdr = hdul[0].header

    camera_date_keys = [
        "HIERARCH SHRPCAP " + key
        for key in ["TimeStamp", "StartCapture", "MidCapture", "EndCapture"]
    ]
    date_keys = ["DATE_OBS", "HIERARCH PLANMAP UTC-OBS"]
    hp.setCombinedHeader(
        hdr,
        hdr1,
        hdr2,
        camera_date_keys,
        lambda date1, date2: (
            hp.averageDates(date1, date2, "%Y-%m-%dT%H:%M:%S.%f") + "Z"
        ),
    )

    hp.setCombinedHeader(
        hdr,
        hdr1,
        hdr2,
        date_keys,
        lambda date1, date2: hp.averageDates(date1, date2, "%Y-%m-%dT%H:%M:%S.%f"),
    )
    average_keys = [
        "HIERARCH SHRPCAP JDStartCapture",
        "HIERARCH SHRPCAP JDMidCapture",
        "HIERARCH SHRPCAP JDEndCapture",
        "HIERARCH PLANMAP ET-OBS",
        "HIERARCH PLANMAP SUBPOINT LAT",
        "HIERARCH PLANMAP SUBPOINT LON",
        "HIERARCH PLANMAP SUBSOL LAT",
        "HIERARCH PLANMAP SUBSOL LON",
        "HIERARCH PLANMAP LIGHT-TIME",
        "HIERARCH PLANMAP DISTANCE",
        "HIERARCH SHRPCAP Temperature",
    ]

    if (
        "HIERARCH SHRPCAP JDMidCapture" in hdr
        and hdr["HIERARCH SHRPCAP JDMidCapture"] > 2460938.0
    ):  # SMH 5/1/2026 for addition of EAF focuser
        average_keys.append("HIERARCH SHRPCAP Focuser Temperature")

    hp.setCombinedHeader(
        hdr,
        hdr1,
        hdr2,
        average_keys,
        lambda val1, val2: (float(val1) + float(val2)) / 2.0,
    )

    hp.averageCoors(hdr, hdr1, hdr2)

    hp.sumHdrNum(hdr, hdr1, hdr2, "HIERARCH SHRPCAP FrameCount")

    hp.setCombinedHeader(
        hdr,
        hdr1,
        hdr2,
        ["HIERARCH SHRPCAP Duration"],
        lambda val1, val2: str(round(float(val1[:-1]) + float(val2[:-1]), 3)) + "s",
    )

    hdul1.close()
    hdul2.close()
    return hdul


def process_L1Y(output_path, processing_mode="656HIA"):
    """
    Purpose
    Creates and saves L1, L2, and L3 fits files for an observation

    Parameters
    -------------------
    output_path: str
        - path to parent directory to save new directories in
    processing_mode: "656HIA" | "889CH4", optional
        - Specifies which filters are used as continuum for calculating ammonia transmission map

    Returns
    --------------------
    None

    """

    # set up file structure

    unprocessed_dir = Path(output_path / "unprocessed_L1")
    os.makedirs(output_path / "L1", exist_ok=True)
    os.makedirs(output_path / "L2", exist_ok=True)
    os.makedirs(output_path / "L3", exist_ok=True)

    files = [
        file
        for file in os.listdir(unprocessed_dir)
        if "map" in file and not "WV" in file
    ]
    filePairs, missing_sci_filters, incomplete_sci_filters = hp.getFilePairs(
        files, processing_mode=processing_mode
    )
    colorFiles, missing_color_filters = hp.getColorFiles(
        files, processing_mode=processing_mode
    )

    if len(missing_color_filters):
        print(", ".join(missing_color_filters))
        logger.warning(
            "Missing color filters: "
            + ", ".join(missing_color_filters)
            + ". Some output files will be missing"
        )
    if len(missing_sci_filters):
        logger.warning(
            "Missing science filters: "
            + ", ".join(missing_sci_filters)
            + ". Some output files will be missing"
        )
    if len(incomplete_sci_filters):
        logger.warning(
            "some scientific filters appear only once, processing will use only one file for the filters: "
            + ", ".join(incomplete_sci_filters),
        )

    # create L1 and L2 fits files for rgb filters
    for file in colorFiles:
        save_l12_rgb_fits(unprocessed_dir / file, output_path)

    # create L1 files for scientific filters
    print("@@@@@@@@ filePairs=", filePairs)
    l1SciFiles = []
    for f1, f2 in filePairs:
        # write L1 files
        filter = hp.get_filter(f1)
        date_prefix = hp.get_avg_date_prefix(f1, f2)
        fnout = hp.createL1FileName(filter, date_prefix)
        hdul = create_l1_sci_fits(unprocessed_dir / f1, unprocessed_dir / f2)
        hdul.writeto(output_path / "L1" / fnout, overwrite=True)
        l1SciFiles.append((filter, date_prefix, hdul))
    sciFiles = {ele[0]: ele for ele in l1SciFiles}

    # create L2 files

    OI_hdul2, NH3_hdul2, CH4_hdul2, HIA_hdul2 = None, None, None, None

    # create OI l2 file
    if "632OI" in sciFiles:
        OI_filter, OI_date, OI_hdul = next(
            ele for ele in l1SciFiles if "632OI" == ele[0]
        )
        OI_filename = hp.createL2Filename(OI_date, OI_filter)
        OI_hdul2 = OI_hdul.copy()
        OI_hdul2[0].data = hp.normalizeBrightness(OI_hdul[0], OI_hdul[4])
        OI_hdul2.writeto(output_path / "L2" / OI_filename, overwrite=True)
        OI_hdul.close()

    # create HIA L2 file
    if "656HIA" in sciFiles and processing_mode == "656HIA":
        print(l1SciFiles)
        HIA_filter, HIA_date, HIA_hdul = next(
            ele for ele in l1SciFiles if "656HIA" == ele[0]
        )
        HIA_hdul2 = HIA_hdul.copy()
        HIA_hdul2[0].data = hp.normalizeBrightness(HIA_hdul[0], HIA_hdul[4])
        HIA_filename = hp.createL2FileName(HIA_date, HIA_filter)
        HIA_hdul2.writeto(output_path / "L2" / HIA_filename, overwrite=True)
        HIA_hdul.close()

    # write NH3 hdul l2
    if (
        "647NH3" in sciFiles
        and OI_hdul2
        and not (processing_mode == "656HIA" and not HIA_hdul2)
    ):
        NH3_filter, NH3_date, NH3_hdul = next(
            ele for ele in l1SciFiles if "647NH3" == ele[0]
        )
        NH3_hdul2 = NH3_hdul.copy()
        NH3_map = hp.normalizeBrightness(NH3_hdul[0], NH3_hdul[4])

        NH3_hdul2[0].data = hp.getNH3WaveContData(
            NH3_map,
            OI_hdul2[0].data,
            processing_mode=processing_mode,
            HIAMap=(HIA_hdul2 and HIA_hdul2[0].data) or None,
        )
        NH3_filename = hp.createL2Filename(NH3_date, NH3_filter)
        NH3_hdul2.writeto(output_path / "L2" / NH3_filename, overwrite=True)
        NH3_hdul.close()
    else:
        raise
        logger.warning("Missing required filters to compute NH3 transmission map")

    # Write CH4 L2
    if "620CH4" in sciFiles and OI_hdul2:
        CH4_filter, CH4_date, CH4_hdul = next(
            ele for ele in l1SciFiles if "620CH4" == ele[0]
        )
        CH4_hdul2 = CH4_hdul.copy()
        methane_map = hp.normalizeBrightness(CH4_hdul[0], CH4_hdul[4])
        CH4_hdul2[0].data = hp.getMethaneTransmission(methane_map, OI_hdul2[0].data)
        CH4_hdul2[0].header["CALIBRAT"] = 0.897
        CH4_filename = hp.createL2Filename(CH4_date, CH4_filter)
        CH4_hdul2.writeto(output_path / "L2" / CH4_filename, overwrite=True)
        CH4_hdul.close()
    else:
        logger.warning(
            "Missing required filters for computing methane transmission map"
        )

        # cloud pressure

    if NH3_hdul2 and CH4_hdul2:
        CH4_hdul3 = CH4_hdul2.copy()
        CH4_hdul3[0].data = cp.computeCloudPressure(
            CH4_hdul2[0].data, NH3_hdul2[0].data
        )
        CH4_hdul3[0].header["HIERARCH KEFF CH4620"] = 0.427
        CH4_hdul3[0].header["TELESCOP"] = "C11"
        CH4_hdul3[0].header["INSTRUME"] = "ASI120MM"
        CH4_hdul3[0].header["BUNIT"] = "Cloud-top Press"
        CH4_l3_filename = date_prefix + "-Jupiter_" + "L3PCld_S0.fits"
        CH4_hdul3[0].header["FILENAME"] = CH4_l3_filename
        CH4_hdul3.writeto(output_path / "L3" / CH4_l3_filename, overwrite=True)
        CH4_hdul3.close()
    else:
        logger.warning("Missing required filters to compute cloud pressure")

    # ammonia mole fraction
    if NH3_hdul2 and CH4_hdul2:
        NH3_hdul3 = NH3_hdul2.copy()
        NH3_hdul3[0].data = cp.computeAmmoniaMoleFraction(
            CH4_hdul[0].data, NH3_hdul3[0].data
        )
        NH3_hdul3[0].header["HIERARCH KEFF CH4620"] = 0.427
        NH3_hdul3[0].header["HIERARCH KEFF NH3647"] = 2.955
        NH3_hdul3[0].header["TELESCOP"] = "C11"
        NH3_hdul3[0].header["INSTRUME"] = "ASI120MM"
        NH3_hdul3[0].header["BUNIT"] = "Mole Fraction"
        NH3_l3_filename = date_prefix + "-Jupiter_" + "L3fNH3_S0.fits"

        NH3_hdul3[0].header["FILENAME"] = NH3_l3_filename
        NH3_hdul3.writeto(output_path / "L3" / NH3_l3_filename, overwrite=True)
        NH3_hdul3.close()
        NH3_hdul2.close()
        CH4_hdul2.close()
    else:
        logger.warning("Missing required filters for computing NH3 transmission map")

    if not "656HIA" in missing_sci_filters and processing_mode == "656HIA":
        HIA_hdul2.close()

    if not "632OI" in missing_sci_filters:
        OI_hdul2.close()


@contextmanager
def log_warnings(logger, context=""):

    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            yield
    finally:
        for warning in caught:
            logger.warning(
                f"{context}: {warning.message} ({warning.filename}:{warning.lineno})"
            )


def run_process_l1y_pipeline():
    initialize_logger()
    start = time.perf_counter()
    fail_count, success_count = 0, 0

    with open(file="config/config.json", mode="r") as config_json:
        config = json.load(config_json)
        date_string = config["date_string"]
        output_dir = Path(config["fits_output_dir"]) / date_string
        if not pathlib.Path.exists(output_dir):
            logger.error("Cannot find directory: " + str(output_dir))
            return

        processing_mode = config.get("processing_mode", None)
        # logger.info("running processL1Y on: " + str(output_dir))

        if not processing_mode:
            logger.warning(
                "processing mode not specified in configuration, defaulting to 656 HIA"
            )

        os.makedirs(output_dir, exist_ok=True)

        for obskey in os.listdir(output_dir):
            full_path = os.path.join(output_dir, obskey)
            if not os.path.isdir(full_path):
                continue

            try:
                logger.info("processing " + obskey)
                with log_warnings(logger, context=obskey):
                    process_L1Y(output_dir / obskey, processing_mode)
                success_count += 1
            except FileProcessingError as e:
                logger.exception(
                    f"failed to convert {obskey} into unprocessed fits: {e}",
                    stacklevel=2,
                )
                fail_count += 1
                raise

        duration: float = time.perf_counter() - start

        # logger.info(f"files processed: {success_count}")
        # logger.info(f"files failed: {fail_count}")
        logger.info(f"Duration of processL1Y: {duration:.4f} seconds")


if __name__ == "__main__":
    run_process_l1y_pipeline()
