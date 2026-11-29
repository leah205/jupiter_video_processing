#include <opencv2/opencv.hpp>
#include <nlohmann/json.hpp>

#ifndef SHARPEN_H
#define SHARPEN_H

extern "C"
{
#include "wavelib.h"
}

using nlohmann::json;
using SharpeningMap = std::map<int, double>;

struct SharpeningConfig
{
    int decomp_levels{4};
    std::string method{"db4"};
    SharpeningMap level_sharpenings;
};

void sharpen(const cv::Mat &image, cv::Mat &result);

class WaveletSharpener
{
private:
    SharpeningConfig config;
    void validate_sharpening();

public:
    // WaveletSharpener(int levels = 4, std::string method = "db4") : config{.decomp_levels = levels,
    //                                                                       .method = method,
    //                                                                       .level_sharpenings = {}} {
    //                                                                };
    WaveletSharpener(SharpeningConfig config_input);
    cv::Mat runSharpening(const cv::Mat &image) const;

    // void addLevelSharpening(const int level, const double amplification);
    json get_sharpening_config() const;
};

#endif