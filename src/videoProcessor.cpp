#include <opencv2/opencv.hpp>
#include <numeric>
#include <iostream>
#include <optional>
#include <string>
#include <sstream>
#include <iomanip>
#include <filesystem>
#include <fstream>

#include <cmath>

#include "stack.h"
#include "align.h"
#include "helpers.h"
#include "videoProcessor.h"
#include "frameInfo.h"

#include "sharpen.h"

using nlohmann::json;

/**
 * @brief processes frame and returns frameInfo object
 *
 * changes frame data type to be one channel. Returns binary planet mask and frame in struct object
 *
 * @param frame
 */
frameInfo VideoProcessor::processFrame(cv::Mat frame) const
{
    frameInfo newFrame;
    extract_channel(frame);
    cv::Mat planet_mask = get_planet_mask(frame);
    smooth_mask(planet_mask);
    newFrame.frame = frame;
    newFrame.planet_mask = planet_mask;
    return newFrame;
    // frames.push_back(newFrame);
};

/**
 * @brief aligns frames to reference
 *
 * aligns frames to contain matrices of sharpest frames
 * with centroid aligned to first frame
 *
 * @param frames
 */
void VideoProcessor::alignFrames(std::vector<frameInfo> &frames)
{
    Aligner aligner{};
    std::cout << "aligning frames..." << std::endl;
    std::vector<frameInfo> aligned_frames{};
    frameInfo ref_frame = frames[0];
    aligner.setRefFrame(ref_frame);
    for (size_t i = 1; i < frames.size(); i++)
    {
        frames[i] = aligner.alignFrame(frames[i]);
    }
};

/**
 * @brief stacks selected aligned frames
 *
 * returns 16-bit stacked frame with pixel intensities averaged among aligned selected frames
 *
 * @param frames
 */

cv::Mat VideoProcessor::stackFrames(const std::vector<frameInfo> &frames) const
{
    cv::Mat output;

    std::cout << "stacking " << frames.size() << " frames..." << std::endl;
    output = stack_frames(frames);

    return output;
}

/**

/**
 * @brief reads frames from .avi file into vector of processed frameInfo objects
 *
 * @param input_path
 * @return std::vector<frameInfo>
 */

std::vector<frameInfo> VideoProcessor::readFrames(const std::string input_path) const
{
    bool ret;
    cv::Mat frame;
    std::vector<frameInfo> frames;
    cv::VideoCapture cap(input_path);
    int frame_num = cap.get(cv::CAP_PROP_FRAME_COUNT);
    int fps = cap.get(cv::CAP_PROP_FPS);

    if (!cap.isOpened())
    {
        throw std::runtime_error("Error: video object was not opened successfully");
    }

    while (true)
    {

        ret = cap.read(frame);

        if (!ret)
        {
            break;
        }

        frames.push_back(processFrame(frame));
    }
    return frames;
}

/**
 * @brief Runs pipeline lucky imaging pipeline
 *
 * reads video, selects 25% highest quality frames, aligns them to highest quality frame, stacks them,
 * corrects for background noise, applies wavelet sharpening to frame, and saves sharpened and unsharpened frame
 *
 *
 * @param input_path
 * @param output_path
 */

void VideoProcessor::processVideo(const std::string_view input_path, const std::string_view output_path, std::string filter)
{
    std::size_t pos = input_path.find_last_of('/');
    std::string_view filename = input_path.substr(pos + 1);
    cv::Mat sharpened_frame{};
    std::vector<frameInfo>
        frames = readFrames(std::string{input_path});
    if (!frames.size())
    {
        throw std::runtime_error("frames vector is empty for: " + std::string{filename});
    }

    int stacked_frames_num;

    float stack_perc = (m_config.select_config.count(filter)) ? m_config.select_config[filter] : m_config.select_config["default"];
    std::cout << "count" << m_config.select_config["default"] << std::endl;
    stacked_frames_num = ceil(stack_perc * frames.size());
    std::cout << "selecting " + std::to_string(stack_perc) + " of frames" << std::endl;
    std::vector<frameInfo> selected_frames = ::selectFrames(quality_scorer, frames, stacked_frames_num);
    std::cout << "select num: " << selected_frames.size() << std::endl;
    alignFrames(selected_frames);

    cv::Mat stacked_frame = stackFrames(selected_frames);
    subtract_background_signal(stacked_frame);
    stacked_frame.convertTo(stacked_frame, CV_16UC1, 65535.0 / 255.0);

    std::string prefix = std::string{filename.substr(0, filename.size() - 4)} + "_Stacked";
    json metadata =
        {
            {"orig_frames", frames.size()}, {"stacked_frames", stacked_frames_num}, {"stack_perc", stack_perc}, {"filter", filter}, {"date_prefix", filename.substr(0, filename.find("-Jupiter"))}};

    if (m_config.run_sharpening)
    {
        const SharpeningConfig &sharpen_config = (m_config.filter_sharpen_configs.count(filter)) ? m_config.filter_sharpen_configs.at(filter) : m_config.filter_sharpen_configs.at("default");
        metadata["sharpen_config"] = sharpen_config_to_json(sharpen_config);
        const WaveletSharpener sharpener{sharpen_config};
        sharpened_frame = sharpener.runSharpening(stacked_frame);
    }

    saveOutput(metadata, stacked_frame, sharpened_frame, output_path);
}

/**
 * @brief saves output
 *
 * saves generated png files along with json with sharpening configuration to the output directory.
 *
 * @param metadata
 * @param frame
 * @param sharpened_frame
 * @param output
 */
void VideoProcessor::saveOutput(const json metadata, const cv::Mat &frame, const cv::Mat &sharpened_frame, const std::string_view output) const
{
    std::string date_prefix = metadata["date_prefix"].get<std::string>();
    std::string filter = metadata["filter"].get<std::string>();
    std::string prefix = date_prefix + "-Jupiter_" + filter;
    std::string output_path = std::string{output};

    std::filesystem::create_directories(output_path);
    std::string output_stacked = output_path + "/" + prefix + ".png";
    cv::imwrite(output_stacked, frame);

    if (!sharpened_frame.empty())
    {
        std::string output_sharpened = output_path + "/" + prefix + "_WV.png";
        cv::imwrite(output_sharpened, sharpened_frame);
    }
    std::ofstream metadata_file(output_path + "/" + prefix + ".json");
    metadata_file << metadata.dump(4);
};

/**
 * @brief
 *
 * @return std::vector<std::string>
 */

std::vector<std::string> VideoProcessor::getFilters(void) const
{
    return m_config.filters;
}
