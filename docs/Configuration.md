## Configuration

The pipeline configuration is specified in `config/config.json`. This file defines the input and output directories, the observation date, the filters to process, and the settings for video processing.

The available configuration parameters are described below:

- **`video_input_dir`**: Directory containing the `.avi` input files to be processed.

- **`png_output_dir`**: Directory where the generated PNG files will be stored. This directory will be created automatically if it does not already exist.

- **`fits_output_dir`**: Directory where the generated FITS files will be stored. This directory will be created automatically if it does not already exist.

- **`date_string`**: Date prefix identifying the observation to be processed. Must follow the format `YYYYMMDDUT`.

- **`filters`**: List of filter identifiers specifying which input videos should be processed.

- **`video_config`**: Contains the configuration for the video processing stage. This object should include a `"default"` configuration and may also contain filter-specific configurations.

  Each configuration specifies:
  - **`stack_percentage`**: Fraction of the available frames to select for stacking (e.g. `0.25` selects the sharpest 25% of frames).
  - **`sharpening`**: Wavelet sharpening preset to use. Currently supported options are `"default"` and `"coarse"`.

  Filter-specific configurations override the default configuration. If a filter does not have a corresponding configuration, the `"default"` configuration is used. If an individual parameter is missing from a filter-specific configuration, the corresponding default parameter is used.

  Filter matching currently works by checking whether the given filter is in the filename, so the name of the filter specified does not have restrictions.


- **`run_sharpening`**: Boolean specifying whether wavelet-sharpened PNG files should be generated during the video processing stage. Defaults to `false` if omitted.

- **`processing_mode`**: "656HIA" or "889CH4". Specifies which filters are used for the continuum reference to calculate the ammonia transmission map

- **`observation_ordering`**: list of strings specifying the ordering of wavelength numbers for the filters in each observation. Used to sort the files into observations.

### Example Configuration

```json
{
    "video_input_dir": "results/video_data",
    "png_output_dir": "results/png_data",
    "fits_output_dir": "results/FITS",
    "date_string": "20261110UT",
    "filters": [
        "620CH4",
        "647NH3",
        "656HIA",
        "632OI",
        "685NIR",
        "550GRN",
        "450BLU",
        "889CH4"
    ],
    "run_sharpening": true,
    "video_config": {
        "default": {
            "stack_percentage": 0.25,
            "sharpening": "default"
        },
        "889": {
            "stack_percentage": 0.5,
            "sharpening": "coarse"
        }
    },
    "processing_mode": "656HIA",
    "observation_ordering": [
    "889",
    "656",
    "632",
    "620",
    "647",
    "647",
    "620",
    "632",
    "656",
    "685",
    "550",
    "450",
]

}
```