#include <opencv2/opencv.hpp>
#include "sharpen.h"

extern "C"
{
#include "wavelib.h"
}

using nlohmann::json;

void validate_sharpen_config(SharpeningConfig config)
{
    for (const auto &[level, amp] : config.level_sharpenings)
    {
        if (level > config.decomp_levels)
        {
            throw std::runtime_error(std::string{level} + " is greater than maximum decomposition levels " + std::string{config.decomp_levels});
        }
    }
};

WaveletSharpener::WaveletSharpener(SharpeningConfig config_input) : config{config_input} {
                                                                    };

/**
 * @brief gets configuration for sharpening
 *
 * Creates json object with configuration (levels and amplitude) used to run sharpening
 *
 * @return json
 */

json sharpen_config_to_json(SharpeningConfig config)
{
    json levels_config;
    for (const auto &[level, amp] : config.level_sharpenings)
    {
        double rounded_amp = std::round(amp * 100.0) / 100.0;
        levels_config[std::to_string(level)] = rounded_amp;
    };
    std::cout << levels_config.dump() << std::endl;
    json json_config = {{"method", config.method}, {"sharpening levels", levels_config}};
    return json_config;
}

SharpeningConfig WaveletSharpener::get_config() const
{
    return config;
};

/**
 * @brief performs wavelet sharpening
 *
 * Performs swt wavelet decomposition and uses sharpening config to sharpen at each decomposition level
 * by specified amplitude factor. Performs inverse transform to reconstruct image and store in result.
 *
 * @param image
 * @param result
 */
cv::Mat WaveletSharpener::runSharpening(const cv::Mat &image) const
{
    std::cout << "sharpening..." << std::endl;
    wave_object obj = wave_init(config.method.c_str());
    cv::Mat input;
    cv::Mat result;

    int size = image.rows * image.cols;
    std::vector<double> input_v(size), diff_v(size), output_v(size);
    double *cLH, *cHL, *cHH;
    int ir, ic;
    image.convertTo(input, CV_64F, 255.0 / 65535.0);

    input_v.assign(input.datastart, input.dataend);
    wt2_object wt = wt2_init(obj, "swt", input.rows, input.cols, config.decomp_levels);
    // setWTConv(wt, "direct");
    double *wavecoeffs = swt2(wt, input.ptr<double>(0));

    for (const auto &[level, amp] : config.level_sharpenings)
    {
        std::cout << "level: " << level << ", amp: " << amp << std::endl;
        char H[] = "H";
        char V[] = "V";
        char D[] = "D";

        cLH = getWT2Coeffs(wt, wavecoeffs, level, H, &ir, &ic);
        cHL = getWT2Coeffs(wt, wavecoeffs, level, V, &ir, &ic);
        cHH = getWT2Coeffs(wt, wavecoeffs, level, D, &ir, &ic);

        for (int i = 0; i < ir; i++)
        {
            for (int j = 0; j < ic; j++)
            {
                *(cLH++) *= amp;
                *(cHL++) *= amp;
                *(cHH++) *= amp;
            }
        }
    }

    // dispWT2Coeffs(cLL, ir, ic);
    iswt2(wt, wavecoeffs, output_v.data());
    result = cv::Mat(input.rows, input.cols, CV_64F, &output_v.front());

    // showDetailMap(input, result);

    result.convertTo(result, CV_16UC1, 65535.0 / 255.0);
    // cv::imshow("sharpened", result);
    // cv::waitKey(0);

    // wt2_summary(wt);
    free(wavecoeffs);
    wave_free(obj);
    wt2_free(wt);

    return result;
}

// /**
//  * @brief adds wavelet layer and corresponding amplification factor for sharpening
//  *
//  *
//  *
//  * @param level layer for wavelet decomposition, specifies spatial scale for sharpening
//  * @param amplification amplification factor, specifies factor to multiply decomposed wavelet coefficients
//  */

// void WaveletSharpener::addLevelSharpening(const int level, const double amplification)
// {
//     if (level > 5 || level < 1)
//     {
//         throw std::runtime_error("wavelet sharpening layer must be between 1 and 5");
//     }

//     if (amplification <= 0)
//     {
//         throw std::runtime_error("amplification must be positive");
//     }
//     config.level_sharpenings[level] = amplification;
// };
