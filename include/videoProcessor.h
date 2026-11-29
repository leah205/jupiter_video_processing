#include <opencv2/opencv.hpp>
#include "align.h"
#include "limit.h"
#include "frameInfo.h"
#include "quality.h"
#include "sharpen.h"
#include <nlohmann/json.hpp>
#include "configuration.h"

using nlohmann::json;

#ifndef VIDEO_H
#define VIDEO_H

class VideoProcessor
{
private:
    typedef struct VideoData
    {
        int total_frames{};
        int num_stacked{};
        double stack_percentage{};
        std::string filter{};
        std::string sharpening{};
        std::string date_prefix{};

    } VideoData;

    FrameQuality quality_scorer = FrameQuality(QualityMetric::GRADIENT);
    std::vector<frameInfo> frames;
    std::string input_dir;
    std::string output_dir;
    Config m_config;

public:
    VideoProcessor(Config config) : m_config{config} {};

    frameInfo processFrame(cv::Mat frame) const;

    void saveOutput(const json metadata, const cv::Mat &frame, const cv::Mat &sharpened_frame, const std::string_view output) const;

    std::vector<frameInfo> readFrames(const std::string input_path) const;

    void processVideo(const std::string_view input_path, const std::string_view output_path, std::string filter);

    cv::Mat stackFrames(const std::vector<frameInfo> &frames) const;

    void alignFrames(std::vector<frameInfo> &frames);

    std::vector<std::string> getFilters(void) const;
};

#endif