## Process L1Y

This segment of the pipeline processes FITS radiance maps and computes scientific parameters from the observations.

## Output Structure

Process L1Y consists of three stages (L1, L2, L3), each producing output in a separate folder. The output of each stage is used as input for the subsequent stage.

## L1

Unprocessed L1 observations contain two filters for each scientific image. Each pair of scientific filter images is combined into a single FITS file using pixel averaging. RGB images are left unchanged.

## L2

L2 contains normalized brightness maps, calculated by dividing the radiance maps by their average radiance. The average is calculated using all pixels with an emission angle below 80° to minimize the effects of limb darkening.

L2 also produces normalized transmission maps for methane and ammonia.

### Methane Transmission

Methane transmission is calculated by dividing the methane absorption map by its continuum reference map:

$$
T_{CH_4} = 0.897 \cdot \frac{\mathrm{methaneMap}}{\mathrm{contMap}}
$$

where 0.897 is an empirical calibration coefficient.

### Ammonia Transmission

Ammonia transmission is calculated using one of two processing modes:

**656HIA:** Estimates the continuum brightness at 647 nm (NH₃ absorption band) using a weighted average of the 632 nm (OI) and 656 nm (HIA) reference images.

$$
T_{NH_3} =
0.964 \cdot
\frac{\mathrm{NH3Map}}
{(1-x)\mathrm{IOMap}+x\mathrm{HIAMap}}
$$

where $x=0.625$.

**889CH4:** Uses the 632 nm (OIMap) image directly as the continuum reference:

$$
T_{NH_3} = 0.964 \cdot \frac{\mathrm{NH3Map}}{\mathrm{OIMap}}
$$

where 0.964 is an empirical calibration coefficient.

## L3

L3 contains FITS maps of ammonia mole fraction (ppm) and cloud pressure (mb). Both quantities are derived from the methane and ammonia transmission maps using the Beer–Lambert law.

The optical depth is calculated from transmission as:

$$
\tau = -\ln(T)
$$

Optical depth is then converted into molecular column abundance using the effective absorption cross section of each gas.

### Computing Cloud Pressure

Cloud pressure is estimated by calculating the methane optical depth, converting it into a methane column abundance, and using this to estimate the atmospheric pressure at the cloud level:

$$
P_{\mathrm{cloud}} =
\frac{N_{CH_4} \cdot \mathrm{amagat} \cdot g \cdot \mu}
{f_{CH_4} \cdot P_{\mathrm{STP}} \cdot 2}
$$

where $N_{CH_4}$ is the methane column abundance, $g$ is gravitational acceleration, $\mu$ is the mean molecular weight, $f_{CH_4}$ is the assumed methane mole fraction, and $P_{\mathrm{STP}}$ is the standard atmospheric pressure.

### Computing Ammonia Mole Fraction

The ammonia mole fraction is estimated by comparing the ammonia and methane column abundances. Methane acts as a reference gas with a known assumed mole fraction:

$$
f_{NH_3} =
f_{CH_4} \cdot
\frac{N_{NH_3}}{N_{CH_4}}
\cdot 10^6
$$

## Error Handling

The pipeline is designed to be resilient to missing files and incomplete data. If headers are mising in the input data, these headings will not
be present in the processed fits files. If one rgb file or two scientific data files are missing, the L1 and L2 files for the corresponding filter will be absent. If one scientific filter in the pair is missing, these files will be based solely on the data from the scientific file present. Additionally, Since some of the L2 and L3 files for CH4, NH3, ammonia mole fraction, and cloud pressure rely on other filters for processing, these files will be absent if any of the filters used for their processing are absent. In any of these cases warnings will be found in `LogFile.txt' inside of the output directory. 



