import json
import os
import time
from pathlib import Path

from astropy.io import fits

import python.cloud_pressure as cp
import python.process_L1Y_helpers as hp
from python.logger import initialize_logger, logger

# def process_L1Y(output_path, processing_mode="656HIA"):


def save_l12_rgb_fits(input_path: Path, output_path: Path):
    file = input_path.split("/")[-1]
    hdul = fits.open(input_path)
    fnout = file[:32] + "_L1Map.fits"
    hdul.writeto(output_path + "/L1/" + fnout, overwrite=True)
    fnout = file[:26] + "Map_L2T" + file[26:29] + ".fits"
    hdul[0].data = hp.normalizeBrightness(hdul[0], hdul[4])
    hdul.writeto(output_path + "/L2/" + fnout, overwrite=True)


def create_l1_sci_fits(p1: Path, p2: Path):
    f1, f2 = p1.name, p2.name
    hdul1 = fits.open(p1)
    hdul2 = fits.open(p2)

    hdu = fits.PrimaryHDU(hp.avgData(0, hdul1, hdul2))

    lonArr = fits.ImageHDU(hdul1[1].data)
    latArr = fits.ImageHDU(hdul2[2].data)

    incidenceArr = fits.ImageHDU(hp.avgData(3, hdul1, hdul2))
    emissionArr = fits.ImageHDU(hp.avgData(4, hdul1, hdul2))
    # average radiance

    # populates header
    hdul = fits.HDUList([hdu, lonArr, latArr, incidenceArr, emissionArr])
    hdr1, hdr2 = hdul1[0].header, hdul2[0].header
    hdul[0].header = hdul1[0].header.copy()
    hdr = hdul[0].header
    hdr["DATE-OBS"] = hp.averageDates(
        hdr1["DATE-OBS"], hdr2["DATE-OBS"], "%Y-%m-%dT%H:%M:%S.%f"
    )
    hp.averageCameraDates(hdr, hdr1, hdr2, "TimeStamp")
    hp.averageCameraDates(hdr, hdr1, hdr2, "StartCapture")
    hp.averageCameraDates(hdr, hdr1, hdr2, "MidCapture")
    hp.averageCameraDates(hdr, hdr1, hdr2, "EndCapture")
    hp.averageHdrNum(hdr, hdr1, hdr2, "HIERARCH SHRPCAP JDStartCapture")
    hp.averageHdrNum(hdr, hdr1, hdr2, "HIERARCH SHRPCAP JDMidCapture")
    hp.averageHdrNum(hdr, hdr1, hdr2, "HIERARCH SHRPCAP JDEndCapture")
    hp.averageHdrNum(hdr, hdr1, hdr2, "HIERARCH PLANMAP ET-OBS")
    prefix = "HIERARCH PLANMAP "
    hdr[prefix + "UTC-OBS"] = hp.averageDates(
        hdr1[prefix + "UTC-OBS"], hdr2[prefix + "UTC-OBS"], "%Y-%m-%dT%H:%M:%S.%f"
    )
    if (
        hdr["HIERARCH SHRPCAP JDMidCapture"] > 2460938.0
    ):  # SMH 5/1/2026 for addition of EAF focuser
        hp.averageHdrNum(hdr, hdr1, hdr2, "HIERARCH SHRPCAP Focuser Temperature")
    hp.averageHdrNum(hdr, hdr1, hdr2, "HIERARCH SHRPCAP Temperature")
    hp.averageCoors(hdr, hdr1, hdr2)

    hp.sumHdrNum(hdr, hdr1, hdr2, "HIERARCH SHRPCAP FrameCount")
    hp.averageHdrNum(hdr, hdr1, hdr2, "HIERARCH PLANMAP SUBPOINT LAT")
    hp.averageHdrNum(hdr, hdr1, hdr2, "HIERARCH PLANMAP SUBPOINT LON")
    hp.averageHdrNum(hdr, hdr1, hdr2, "HIERARCH PLANMAP SUBSOL LAT")
    hp.averageHdrNum(hdr, hdr1, hdr2, "HIERARCH PLANMAP SUBSOL LON")
    hp.averageHdrNum(hdr, hdr1, hdr2, "HIERARCH PLANMAP LIGHT-TIME")
    hp.averageHdrNum(hdr, hdr1, hdr2, "HIERARCH PLANMAP DISTANCE")
    key = "HIERARCH SHRPCAP Duration"
    hdr[key] = str(round(float(hdr1[key][:-1]) + float(hdr2[key][:-1]), 3)) + "s"
    hdul1.close()
    hdul2.close()
    return hdul


def process_L1Y(output_path, processing_mode="656HIA"):
    """


    Purpose
    Parameters
    -------------------
    output_path: str
        path to parent directory to save new directories in
    processing_mode: "656HIA" | "889CH4", optional



    Returns
    --------------------
    None

    """

    # set up file structure

    PMpath = str(output_path)
    os.makedirs(PMpath + "/L1", exist_ok=True)
    os.makedirs(PMpath + "/L2", exist_ok=True)
    os.makedirs(PMpath + "/L3", exist_ok=True)

    files = [file for file in os.listdir(PMpath + "/unprocessed_L1") if "map" in file]
    filePairs = hp.getFilePairs(files, processing_mode=processing_mode)
    colorFiles = hp.getColorFiles(files, processing_mode=processing_mode)
    print(colorFiles)

    # create L1 and L2 fits files for rgb filters
    for file in colorFiles:
        save_l12_rgb_fits(PMpath + "/unprocessed_L1/" + file, PMpath)

    # create L1 files for scientific filters
    print("@@@@@@@@ filePairs=", filePairs)
    l1SciFiles = []
    for f1, f2 in filePairs:
        # write L1 files
        filter = hp.get_filter(f1)
        date_prefix = hp.get_avg_date_prefix(f1, f2)
        fnout = hp.createL1FileName(filter, date_prefix)
        hdul = create_l1_sci_fits(
            PMpath + "/unprocessed_L1/" + f1, PMpath + "/unprocessed_L1" + f2
        )
        hdul.writeto(PMpath + "/L1/" + fnout, overwrite=True)
        l1SciFiles.append((filter, date_prefix, hdul))
    return

    # create L2 files

    # create OI l2 file
    _, OI_date, OI_hdul = next((ele for ele in l1SciFiles if "OI" == ele[0]), None)
    OI_filename = hp.createL2FileName(OI_date)
    OI_hdul2 = hp.normalizeBrightness(OI_hdul[0], OI_hdul[4])
    OI_hdul2.writeto(PMpath + "/L2/" + OI_filename, overwrite=True)
    OI_hdul.close()

    # create HIA L2 file
    _, HIA_date, HIA_hdul = next((ele for ele in l1SciFiles if "HIA" == ele[0]), None)
    HIA_hdul2 = hp.normalizeBrightness(HIA_hdul[0], HIA_hdul[4])
    HIA_filename = hp.createL2FileName(HIA_date)
    HIA_hdul2.writeto(PMpath + "/L2/" + HIA_filename, overwrite=True)
    HIA_hdul.close()

    # Write CH4 L2
    _, CH4_date, CH4_hdul = next((ele for ele in l1SciFiles if "CH4" == ele[0]), None)
    CH4_hdul2 = hp.normalizeBrightness(CH4_hdul[0], CH4_hdul[4])
    CH4_hdul2[0].data = hp.getMethaneTransmission(CH4_hdul2[0].data, CH4_hdul2[0].data)
    CH4_hdul2[0].header["CALIBRAT"] = 0.897
    CH4_filename = hp.createL2FileName(CH4_date)
    CH4_hdul2.writeto(PMpath + "/L2/" + CH4_filename, overwrite=True)
    CH4_hdul.close()

    # write NH3 hdul l2
    _, NH3_date, NH3_hdul = next((ele for ele in l1SciFiles if "NH3" == ele[0]), None)
    NH3_hdul2 = hp.normalizeBrightness(NH3_hdul[0], NH3_hdul[4])
    NH3_hdul2[0].data = hp.getNH3WaveContData(
        NH3_hdul2[0].data,
        OI_hdul2[0].data,
        processing_mode=processing_mode,
        HIAMap=HIA_hdul2[0].data,
    )
    NH3_filename = hp.createL2FileName(NH3_date)
    NH3_hdul2.writeto(PMpath + "/L2/" + NH3_filename, overwrite=True)
    NH3_hdul.close()

    HIA_hdul2.close()
    OI_hdul2.close()

    # write L3 files

    # cloud pressure
    CH4_hdul3 = CH4_hdul2
    CH4_hdul3[0].data = cp.computeCloudPressure(CH4_hdul2[0].data, CH4_hdul3[0].data)
    CH4_hdul3[0].header["HIERARCH KEFF CH4620"] = 0.427
    CH4_hdul3[0].header["TELESCOP"] = "C11"
    CH4_hdul3[0].header["INSTRUME"] = "ASI120MM"
    CH4_hdul3[0].header["BUNIT"] = "Cloud-top Press"
    CH4_l3_filename = date_prefix + "-Jupiter_" + "L3PCld_S0.fits"
    CH4_hdul3[0].header["FILENAME"] = CH4_l3_filename
    CH4_hdul3.writeto(PMpath + "/L3/" + CH4_l3_filename, overwrite=True)
    CH4_hdul3.close()

    # ammonia mole fraction
    NH3_hdul3 = NH3_hdul2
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
    NH3_hdul3.writeto(PMpath + "/L3/" + NH3_l3_filename, overwrite=True)
    NH3_hdul3.close()
    NH3_hdul2.close()
    CH4_hdul2.close()


def run_process_l1y_pipeline():
    initialize_logger()
    start = time.perf_counter()
    fail_count, success_count = 0, 0

    with open(file="config/config.json", mode="r") as config_json:
        config = json.load(config_json)
        date_string = config["date_string"]
        output_dir = Path(config["fits_output_dir"]) / date_string

        processing_mode = (
            config["processing_mode"] if "processing_mode" in config else None
        )
        logger.info("running processL1Y on: " + str(output_dir))

        if not processing_mode:
            logger.warning(
                "processing mode not specified in configuration, defaulting to 656 HIA"
            )

        os.makedirs(output_dir, exist_ok=True)

        for obskey in os.listdir(output_dir):
            full_path = os.path.join(output_dir, obskey)
            if not os.path.isdir(full_path):
                continue
            print(obskey)
            continue
            try:
                process_L1Y(output_dir / obskey, processing_mode)
                success_count += 1
            except Exception as e:
                logger.error(
                    f"failed to convert {obskey} into unprocessed fits: {e}",
                    stacklevel=2,
                )
                fail_count += 1
                raise
        duration: float = time.perf_counter() - start

        logger.info(f"files processed: {success_count}")
        logger.info(f"files failed: {fail_count}")
        logger.info("wrote unprocessed L1 fits files to " + str(output_dir))
        logger.info(f"Duration of processL1X: {duration:.4f} seconds")


if __name__ == "__main__":
    run_process_l1y_pipeline()
