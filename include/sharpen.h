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
    int decomp_levels{5};
    std::string method{"db4"};
    SharpeningMap level_sharpenings;
};

json sharpen_config_to_json(SharpeningConfig config);
void validate_sharpen_config(SharpeningConfig config);

class WaveletSharpener
{
private:
    SharpeningConfig config;
    void validate_sharpening();

public:
    WaveletSharpener(SharpeningConfig config_input);
    cv::Mat runSharpening(const cv::Mat &image) const;
    SharpeningConfig get_config() const;
};

#endif