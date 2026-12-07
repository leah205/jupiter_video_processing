import re


def parse_png_dir(filenames):
    """
    Parse filenames and group them by timestamp and filter name.

    Parameters
    ----------
    filenames : list[str]
        List of PNG filenames.

    Returns
    -------
    dict
        Dictionary with (timestamp, filter_name) tuples as keys
        and lists of filenames as values.
    """
    result = {}

    pattern = re.compile(r"^(\d{4}-\d{2}-\d{2}-\d{4}).*Jupiter_(\d{3})")

    for filename in filenames:
        match = pattern.match(filename)

        if match:
            key = (match.group(1), match.group(2))
            if key not in result:
                result[key] = {"png": [], "json": [], "camera_settings": []}
            timestamp = match.group(1)
            filter_name = match.group(2)

            if filename.endswith("png"):
                result[key]["png"].append(filename)
            if filename.endswith("json"):
                result[key]["json"].append(filename)
            if filename.endswith("CameraSettings.txt"):
                result[key]["camera_settings"].append(filename)

    return dict(result)
