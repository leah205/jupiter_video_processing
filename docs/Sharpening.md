## Sharpening

This pipeline uses the wavelib library (https://github.com/rafat/wavelib) to perform wavelet decomposition and sharpening in c++.


### Wavelets

We utilize the db4 method from wavelib. This uses the daubechies wavelet with 4 vanishing moments.

#### Sharpening Presets

Different presets can be configured that enhance the contrast at different spatial scales/levels by varying amounts.  Enhancing the the lower numbered spatial scales increases the contrast of finer details, while enhancing the higher numbered spatial scales may enhance broader atmospheric structures such as bands. 

The default preset is as follows:
 (spatial scale) x (amplitude)
 2 x 6.0
 3 x 5.0
 4 x 2.0

 coarse:
 3 x 3.0
 4 x 2.0

The coarse preset is designed for sharpening of 889CH4 filters while the default preset is designed for the rest of the scientific/rgb filters. To adjust these presets, ...


