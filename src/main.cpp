#include <iostream>
#include <opencv2/opencv.hpp>
#include <string>
#include <plog/Log.h>
#include <plog/Initializers/RollingFileInitializer.h>
#include <sstream>
#include "videoProcessor.h"
#include "helpers.h"
#include "align.h"
#include "stack.h"
#include "quality.h"
#include <optional>
#include <fstream>
#include <nlohmann/json.hpp>
#include "configuration.h"
using nlohmann::json;

int main()
{
    double duration = static_cast<double>(cv::getTickCount());
    std::ifstream config_f("config/config.json");
    json config_data = json::parse(config_f);
    std::cout << config_data.dump() << std::endl;
    std::string date_string = config_data["date_string"].get<std::string>();
    std::string output_dir = config_data["png_output_dir"].get<std::string>() + "/" + date_string;
    std::string input_dir = config_data["video_input_dir"].get<std::string>() + "/" + date_string;
    std::string fits_dir = config_data["fits_output_dir"].get<std::string>() + "/" + date_string;
    std::string log_file = config_data["log_file"].get<std::string>();
    std::vector<std::string> filters{config_data["filters"].get<std::vector<std::string>>()};
    fs::create_directories(output_dir);
    fs::create_directories(fits_dir);
    plog::init(plog::info, log_file.c_str());

    if (!std::filesystem::exists(log_file))
    {
        std::ofstream file(log_file);
        file.close();
    }

    Config config;

    try
    {
        config = Config::from_json(config_data);
    }
    catch (const std::exception &e)
    {
        PLOG_ERROR << "invalid sharpening configuration: " << e.what();
        throw;
    }

    VideoProcessor processor{config};

    std::string filter_str{};
    for (size_t i = 0; i < filters.size(); i++)
    {
        if (i > 0)
            filter_str += ",";
        filter_str += filters[i];
    }
    PLOG_INFO
        << "Running video processing on : " << filter_str << " in directory: " << input_dir;

    int failed_count = 0;
    // std::vector<std::string> filepaths;
    std::vector<std::string> filepaths = get_avi_files(fs::path(input_dir));

    for (size_t i = 0; i < filepaths.size(); i++)
    {

        // std::cout << "processing " << filepaths[i] << std::endl;

        try
        {
            std::string filter = get_filter(filepaths[i], filters);
            if (!filters.size() || (std::find(filters.begin(), filters.end(), filter) != filters.end()))
            {
                processor.processVideo(filepaths[i], output_dir, filter);
            }
            // PLOG_INFO << "processed " << filepaths[i];
        }
        catch (const std::exception &e)
        {
            std::cout << "failed to process " << filepaths[i] << ": " << e.what() << std::endl;
            PLOG_ERROR << filepaths[i] << ": " << e.what() << " " << filepaths[i];
            failed_count++;
        }
    }

    duration = static_cast<double>(cv::getTickCount()) - duration;
    duration /= cv::getTickFrequency();
    std::cout << "duration of video processing: " << duration << " s" << std::endl;
    PLOG_INFO << "files processed: " << filepaths.size() - failed_count;
    PLOG_INFO << "files failed: " << failed_count;
    PLOG_INFO << "wrote video processing output to: " << output_dir;
    PLOG_INFO << "duration of video processing run: " << duration << "s";
}
