import os

from astropy.io import fits

import python.cloud_pressure as cp
import python.process_L1Y_helpers as hp

# def process_L1Y(output_path, processing_mode="656HIA"):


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

    PMpath = output_path
    os.makedirs(PMpath + "/L1", exist_ok=True)
    os.makedirs(PMpath + "/L2", exist_ok=True)
    os.makedirs(PMpath + "/L3", exist_ok=True)

    files = os.listdir(PMpath + "/unprocessed_L1")
    filePairs = hp.getFilePairs(files, processing_mode=processing_mode)
    colorFiles = hp.getColorFiles(files, processing_mode=processing_mode)

    # create L1 and L2 fits files for rgb filters
    for file in colorFiles:
        hdul = fits.open(PMpath + "/unprocessed_L1/" + file)
        fnout = file[:32] + "_L1Map.fits"
        hdul.writeto(PMpath + "/L1/" + fnout, overwrite=True)
        fnout = file[:26] + "Map_L2T" + file[26:29] + ".fits"
        hdul[0].data = hp.normalizeBrightness(hdul[0], hdul[4])
        hdul.writeto(PMpath + "/L2/" + fnout, overwrite=True)

    # create L1, L2, and L3 files for scientific filters
    OIContData = None
    HIAContData = None
    CH4ContData = None
    print("@@@@@@@@ filePairs=", filePairs)
    for f1, f2 in filePairs:
        hdul1 = fits.open(PMpath + "/unprocessed_L1/" + f1)
        hdul2 = fits.open(PMpath + "/unprocessed_L1/" + f2)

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
        print(list(hdr.keys()))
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

        # write L1 files
        fnout = hp.createL1FileName(f1, f2)

        hdul.writeto(PMpath + "/L1/" + fnout, overwrite=True)

        fnout = hp.createL2FileName(f1, f2)

        hdul[0].data = hp.normalizeBrightness(hdu, emissionArr)

        # write l2 files
        if "OI" in fnout:
            OIContData = hdul[0].data
        if "CH4" in fnout:
            hdul[0].data = hp.getMethaneTransmission(hdul[0].data, OIContData)
            hdul[0].header["CALIBRAT"] = 0.897
            CH4ContData = hdul[0].data
        if "HIA" in fnout:
            HIAContData = hdul[0].data
        if "NH3" in fnout:
            hdul[0].data = hp.getNH3WaveContData(
                hdul[0].data,
                OIContData,
                processing_mode=processing_mode,
                HIAMap=HIAContData,
            )
            hdul[0].header["CALIBRAT"] = 0.964

        hdul.writeto(PMpath + "/L2/" + fnout, overwrite=True)

        # write L3 files

        if "CH4" in fnout:
            hdul[0].data = cp.computeCloudPressure(CH4ContData, hdul[0].data)
            hdul[0].header["HIERARCH KEFF CH4620"] = 0.427
            hdul[0].header["TELESCOP"] = "C11"
            hdul[0].header["INSTRUME"] = "ASI120MM"
            hdul[0].header["BUNIT"] = "Cloud-top Press"
            hdul[0].header["FILENAME"] = fnout[:30] + "L3PCld_S0.fits"
            hdul.writeto(
                PMpath + "/L3/" + fnout[:30] + "L3PCld_S0.fits", overwrite=True
            )
        if "NH3" in fnout:
            hdul[0].data = cp.computeAmmoniaMoleFraction(CH4ContData, hdul[0].data)
            hdul[0].header["HIERARCH KEFF CH4620"] = 0.427
            hdul[0].header["HIERARCH KEFF NH3647"] = 2.955
            hdul[0].header["TELESCOP"] = "C11"
            hdul[0].header["INSTRUME"] = "ASI120MM"
            hdul[0].header["BUNIT"] = "Mole Fraction"
            hdul[0].header["FILENAME"] = fnout[:30] + "L3fNH3_S0.fits"
            hdul.writeto(
                PMpath + "/L3/" + fnout[:30] + "L3fNH3_S0.fits", overwrite=True
            )

        hdul.close()
        hdul1.close()
        hdul2.close()
