## Sharpening

The pipeline uses the [wavelib](https://github.com/rafat/wavelib) library to perform wavelet decomposition and image sharpening in C++.

### Wavelet Decomposition

The pipeline uses the Daubechies-4 (db4) wavelet, which has four vanishing moments.

wavelet transform, the SWT does not downsample the wavelet coefficients between decomposition levels. This makes the transform translation-invariant, reducing the sensitivity of the sharpening process to small image translations.

### Sharpening Presets

Sharpening is performed by modifying wavelet coefficients at selected spatial scales. Each sharpening preset specifies pairs of spatial scales and amplitude factors to determine which structures are sharpened and the strength of the sharpening at each level.

Lower-numbered spatial scales correspond to finer image details, while higher-numbered scales correspond to broader structures. Consequently, enhancing lower-numbered scales increases the contrast of fine details, whereas enhancing higher-numbered scales can emphasize broader atmospheric structures, such as Jupiter's cloud bands.

The amplitude factor multiplies the corresponding wavelet coefficients. Larger amplitude factors therefore produce stronger enhancement of image features at the associated spatial scale.

The pipeline currently provides two sharpening presets:

**Default**

| Spatial scale | Amplitude |
|---|---:|
| 2 | 6.0 |
| 3 | 5.0 |
| 4 | 2.0 |

**Coarse**

| Spatial scale | Amplitude |
|---|---:|
| 3 | 3.0 |
| 4 | 2.0 |

The `coarse` preset is intended primarily for sharpening images acquired using the 889CH4 filter, while the `default` preset is intended for the remaining scientific and RGB filters.



