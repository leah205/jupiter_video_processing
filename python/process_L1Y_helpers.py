from datetime import datetime

import astropy.units as u
import numpy as np
from astropy.coordinates import SkyCoord

FILTERS = [
    "620CH4",
    "647NH3",
    "656HIA",
    "632OI",
    "685NIR",
    "550GRN",
    "450BLU",
    "889CH4",
]


def getMethaneTransmission(methaneMap, contMap):
    """

    Parameters
    -----------------

    Returns
    -------------
    """
    return np.array((np.asarray(methaneMap) / np.asarray(contMap)) * 0.897)


def getNH3Calibration():
    return (647 - 632) / (656 - 632)


def getNH3WaveContData(
    NH3Map,
    OIMap,
    processing_mode="656HIA",
    HIAMap=None,
):
    """

    Parameters
    -----------------
    NH3Map: np ndarray
        - map of normalized pixel radiance in 647NH3 band
    OIMap: np ndarray
        - map of normalized pixel radiance in 632OI band
    processing_mode: "656HIA" | "889CH4"
        - 656HIA estimates continuum brightness using OI and HIA, 889CH4 uses OI map directly


    Returns
    -------------
    """
    if processing_mode == "656HIA":
        # if not HIAMap or not OIMap or not NH3Map:
        #     raise Exception(
        #         "Missing required filters for computing NH3 transmission map"
        #     )
        x = (647 - 632) / (656 - 632)
        a = (1 - x) * (OIMap)
        b = x * HIAMap
        return 0.964 * NH3Map / (a + b)
    elif processing_mode == "889CH4":
        # if not OIMap or not NH3Map:
        #     raise Exception(
        #         "Missing required filters for computing NH3 transmission map"
        #     )

        return 0.964 * (NH3Map / OIMap)


def getColorFiles(files, processing_mode="656HIA"):
    """
    Gets all fits map file names in list that contain rgb filters

    Parameters
    -----------
    files: list[str]
        -list of fits filenames
    processing_mode: "656HIA" | "889CH4"

    Returns
    -------------
    Array[string]: list of file names
    """
    color_filters = []
    if processing_mode == "656HIA":
        color_filters = ["NIR", "GRN", "BLU"]
    elif processing_mode == "889CH4":
        color_filters = ["NIR", "GRN", "BLU", "889CH4"]

    res = []
    present_filters = []
    for filter in color_filters:
        for file in files:
            if filter in file and "map.fits" in file:
                res.append(file)
                present_filters.append(filter)
    missing_filters = [
        filter for filter in color_filters if (not filter in present_filters)
    ]

    return res, missing_filters


def getFilePairs(files, processing_mode="656HIA"):
    """
    Gets pairs of scientific files for each filter

    Parameters:
    files (Array[string]): list of file names
    processing_mode: "656HIA" or "889CH4


    ", OPTIONAL
        - determines what science filters are included

    Returns:
    Array[Array[string]]: list of file name pairs
    """
    science_filters = []
    if processing_mode == "656HIA":
        science_filters = ["656HIA", "632OI", "620CH4", "647NH3"]
    elif processing_mode == "889CH4":
        science_filters = ["632OI", "620CH4", "647NH3"]

    res = []
    incomplete_filters = []
    missing_filters = []
    print(science_filters)
    for filter in science_filters:
        filePair = []
        for file in files:
            if filter in file and "map.fits" in file:
                filePair.append(file)

        if len(filePair) == 1:  ##!!!SMH handling of missing file in file pair
            filePair.append(filePair[0])  ##!!!reuse the same file twice
            incomplete_filters.append(filter)
        if len(filePair):
            res.append(filePair)
        else:
            missing_filters.append(filter)
        print(filePair)
        print(len(filePair))

    return res, missing_filters, incomplete_filters


def setCombinedHeader(hdr, hdr1, hdr2, key_list, create_new_key):
    """
    For each key in the list, sets output header to the result of the operation function on hdr1 and hdr2, if
    they both exist

    Parameters
    -------------------

    Returns
    ---------------------
    None
    """
    for key in key_list:
        if not key in hdr1 or not key in hdr2:
            continue
        hdr[key] = create_new_key(hdr1[key], hdr2[key])


def averageDates(datestr1, datestr2, format):
    """
    Averages dates and outputs result in specified format
    Parameters:
    datestr1, datestr2 (string): dates to average
    format (string): output date format
    Returns:
    String: average date
    """
    # loses a microsecond
    date1 = datetime.fromisoformat(datestr1)
    date2 = datetime.fromisoformat(datestr2)
    avgDate = datetime.fromtimestamp((date1.timestamp() + date2.timestamp()) / 2)
    return avgDate.strftime(format)


# def averageCameraDates(newHdr, hdr1, hdr2, key):

#     prefix = "HIERARCH SHRPCAP "
#     if (prefix + key) in hdr1 and (prefix + key) in hdr2:
#         newHdr[prefix + key] = (
#             averageDates(hdr1[prefix + key], hdr2[prefix + key], "%Y-%m-%dT%H:%M:%S.%f")
#             + "Z"
#         )


def averageHdrNum(newHdr, hdr1, hdr2, key):
    if (key) in hdr1 and (key) in hdr2:
        newHdr[key] = (float(hdr1[key]) + float(hdr2[key])) / 2.0  ## Hill 3/1/2026


def sumHdrNum(newHdr, hdr1, hdr2, key):
    if (key) in hdr1 and (key) in hdr2:
        newHdr[key] = hdr1[key] + hdr2[key]


# finds midpoint
def averageCoors(newHdr, hdr1, hdr2):
    """
    Averages RA and Dec from headers and put both result into new header
    Parameters
    ------------------
    Returns
    --------------

    """
    if (
        not "HIERARCH SHRPCAP RA" in hdr1
        or not "HIERARCH SHRPCAP RA" in hdr2
        or not "HIERARCH SHRPCAP Dec" in hdr1
        or not "HIERARCH SHRPCAP RA" in hdr2
    ):
        return

    ra1 = hdr1["HIERARCH SHRPCAP RA"]
    ra2 = hdr2["HIERARCH SHRPCAP RA"]
    dec1 = hdr1["HIERARCH SHRPCAP Dec"].split(" ")[0]
    dec2 = hdr2["HIERARCH SHRPCAP Dec"].split(" ")[0]

    coord1 = SkyCoord(ra1, dec1, unit=(u.hourangle, u.deg))
    coord2 = SkyCoord(ra2, dec2, unit=(u.hourangle, u.deg))
    pa = coord1.position_angle(coord2)
    sep = coord1.separation(coord2)
    midcoor = coord1.directional_offset_by(pa, sep / 2)
    newHdr["HIERARCH SHRPCAP RA"] = midcoor.ra.to_string(
        unit=u.hourangle, sep=":", precision=1
    )
    newHdr["HIERARCH SHRPCAP Dec"] = (
        midcoor.dec.to_string(unit=u.deg, sep=":", precision=0, alwayssign=True)
        + " (JNOW)"
    )


def avgData(extension, f1, f2):
    data1 = f1[extension].data
    data2 = f2[extension].data
    return np.array((data1 + data2) / 2)


def createL1FileName(filter, date_prefix):
    fnout = date_prefix + "-Jupiter_" + filter + "_L1Map.fits"
    print(fnout)
    return fnout


def createL2Filename(date_prefix, filter):
    fnout = date_prefix + "-Jupiter_Map_L2T" + filter + ".fits"
    return fnout


def get_filter(filename):
    return next((filter for filter in FILTERS if filter in filename), None)


def get_avg_date_prefix(f1, f2):
    f1Seconds = str(int((float(f1[16]) * 0.1) * 60)).zfill(2)
    f2Seconds = str(int((float(f2[16]) * 0.1) * 60)).zfill(2)
    fileDate = averageDates(f1[:15] + f1Seconds, f2[:15] + f2Seconds, "%Y-%m-%d-%H%M%S")
    seconds = str(int((float(fileDate[16:]) / 60) * 10))
    return fileDate[:15] + "_" + seconds


def normalizeBrightness(radianceArr, emissionArr):
    """

    Parameters
    -----------------

    Returns
    -------------
    """
    rows = radianceArr.shape[1]
    cols = radianceArr.shape[2]
    radianceSum = 0
    radianceCount = 0

    for r in range(rows):
        for c in range(cols):
            # if emissionArr.data[r][c] < 85:
            if emissionArr.data[r][c] < 80.0:
                radianceSum += radianceArr.data[0][r][c]
                radianceCount += 1
    avgRadiance = radianceSum / radianceCount

    return np.array(radianceArr.data / avgRadiance)
