


# Video Processing Repository for Jupiter Atmospheric Structure Research

## Overview

This repository contains a pipeline for automated processing of Jovian atmospheric videos for scientific data analysis.

The pipeline processes filtered `.avi` videos of Jupiter into PNG images (including sharpened versions), and subsequently converts these images into FITS files, both mapped and unmapped.

Documentation for configuring the pipeline can be found in [docs/Configuration.md](docs/Configuration.md).

## Installation

Clone the repository and its submodules:

```bash
git clone --recurse-submodules <REPO_URL>
```

### Setting Up Dependencies



1. Install the required SPICE kernels by following the instructions in the [PlanetMapper SPICE kernel documentation](https://planetmapper.readthedocs.io/en/stable/spice_kernels.html).

   In addition to the kernels listed in the documentation, download `jup349.bsp` from the [NAIF satellite SPK kernels directory](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/satellites).

2. Install the required Python libraries:

   ```bash
   python3 -m pip install -r requirements.txt
   ```

## Usage

### Input Requirements

The pipeline requires an input directory to be specified in `config/config.json` using the `video_input_dir` parameter.

The input directory should contain a subdirectory named according to the `date_string` parameter in `config.json`. This directory must contain:

- **Video files:** Filtered `.avi` files with filenames following the format:

  `YYYY-MM-DD-HHMM_S-Jupiter_NNNFFF.avi`

  Here, `NNNFFF` represents the wavelength number and filter name.

  Example: `2026-11-10-1036_0-Jupiter_889CH4.avi`


- **Camera metadata files:** Corresponding metadata files using the same filename format, but with the `.CameraSettings.txt` suffix instead of `.avi`.

  Example: `2026-11-10-1036_0-Jupiter_889CH4.CameraSettings.txt`

### Building the Video Processing Project

From the repository root directory, run:

```bash
cmake -S . -B build
cmake --build build
```

This builds the C++ executable at `./build/jupiter`.

### Running the Pipeline

The entire pipeline can be executed using:

```bash
python3 -m pipeline
```

This runs the C++ video processing executable followed by the Python processing stages, generating PNG and FITS files from the input videos.

Individual stages can also be run separately:

- **Video processing only:**

  ```bash
  ./build/jupiter
  ```

- **PNG-to-FITS conversion only:**

  ```bash
  python3 convert_fits.py
  ```

#### Fitting and Aligning Jupiter

While the pipeline is running, a popup window will appear.

1. Navigate to the **Disc** tab and select **Fit disc position** and **Fit disc radius** under the *Fit Observation* section.
2. Navigate to the **Controls** tab and adjust the rotation until the image is properly aligned.

The image should look similar to the following example once aligned:

![Example of popup with Jupiter fitted and aligned](images/planetmapper.png)

Once alignment is complete, close the popup. The selected settings will then be applied to every file in the observation.

### Output Structure

The pipeline generates intermediate PNG files, including unsharpened and optionally sharpened versions. These are stored in:

`png_output_dir/date_string`

A JSON file containing the processing configuration and metadata is also generated for each PNG file. This metadata is used to generate FITS headers in `processL1X`.

The FITS output is stored in:

`fits_output_dir/date_string`

This directory will have four subdirectories:


- `unprocessed_L1` subdirectory contains the unmapped and mapped FITS files before further processing.
- `L1`
    - RGB: Same as unprocessed L1, since there is only one image for these filters in the observation
    - Scientific Files: Creates new fits file with incidence, emission, and radiance values averaged between the two files
- `L2`:
  - FITS file with normalized brightness from dividing by average radiance, which is calculated from all pixels with an emission angle < 80 (to avoid effects from limb darkening)
  - Methane: Calculates strength of CH4 absorption by dividing CH4 band reflectance by continuoum(estimated from OI map)
  - NH3: Calculates NH3 absorption by dividing NH3 band reflectance by NH3 continuoum(estimated from HIA and OI maps), accounting for calibration factor
- `L3`:
  - Cloud pressure: computed by finding optical depth of methane, converting into column abundance to find how deep the clouds are
  - ammonia mole fraction: ratio of column densities multiplied by methane mole fraction

A copy of the `config.json` file used for the run is also saved in the observation date directory.

## Methodology

### Video Processing

The video processing stage consists of the following steps:

1. Frame selection
2. Frame alignment
3. Frame stacking
4. Post-processing
5. Image sharpening (if enabled)

#### Frame Selection

The pipeline selects the sharpest 25% of frames for stacking.

Frame sharpness is determined using the average gradient magnitude across the surface of Jupiter. A higher average gradient magnitude indicates greater image intensity variation and is used as an indicator of image sharpness.

#### Frame Alignment

After selecting the frames, they are aligned to a common reference frame.

The reference frame is chosen as the sharpest frame (i.e., the frame with the highest average gradient magnitude). All other selected frames are aligned so that their centroids coincide with the centroid of the reference frame.

#### Frame Stacking

The aligned frames are stacked by computing their average pixel intensity. The resulting stacked image is stored as a 16-bit image.

#### Post-processing

The background noise level is estimated by calculating the average pixel intensity of pixels outside Jupiter's disc. This estimated background value is then subtracted from the image.

#### Sharpening

If sharpening is enabled in the configuration, wavelet decomposition is applied to the output image to enhance features at selected spatial scales.

The default wavelet is Daubechies-4 (db4). A stationary wavelet transform is used to prevent image translation from affecting the sharpening process.

### FITS Processing

The FITS processing stage converts the sharpened and unsharpened PNG images into mapped and unmapped FITS files.

Relevant processing metadata is stored in the FITS headers.

## Logging

A log of each pipeline run is saved in `LogFile.txt`.

The log contains:

- The files processed during the run.
- The execution time of each processing stage.
- The total pipeline execution time.
- Any warnings or processing errors encountered.

## Tools and Libraries

The pipeline uses the following tools and libraries:

- OpenCV
- Plog
- PlanetMapper