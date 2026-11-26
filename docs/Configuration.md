
## Configuration

The configuration for the pipeline is specified in config/config.json. This configuration includes:

- video_input_dir: the directory with the .avi files to be processed
- png_output_dir: the directory where the generated png files will be stored. It does not need to already exist.
- fits_output_dir: the directory where the generated fits files will be stored. It does not need to already exist.
- date_string: The date prefix for the .avi files that specifies the date of the observations to be processed. This must be of the format YYYYMMDDUT
- filters: List of filters for input videos to process
- video_config: Contains configuration for video processing stage of the pipeline. May contain keys for each filter, and should contain a "default" configuration.  Each of these keys has an object value specifying the percentage of frames to stack and the sharpening preset. If any one of these keys is missing for a certain filter, the default configuration is used. Within the video configuration, you can specify the percentage of frames to stack and the wavelet sharpening configuration (currently available options are "default" or "coarse")
- run_sharpening: boolean that specifies whether to generate wavelet sharpened pngs in the video processing stage. If not included, defaults to false

Example:

```
{
    "video_input_dir": "results/video_data",
    "png_output_dir": "results/png_data",
    "fits_output_dir": "results/FITS",
    "date_string": "20261110UT",
    "filters": ["620CH4", "647NH3", "656HIA", "632OI", "685NIR", "550GRN", "450BLU", "889CH4"],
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
    }
}

