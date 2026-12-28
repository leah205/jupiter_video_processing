## Video Proessing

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