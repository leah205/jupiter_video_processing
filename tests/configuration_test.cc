#include <gtest/gtest.h>
#include <nlohmann/json.hpp>
#include "configuration.h"
#include "sharpen.h"

using nlohmann::json;

json make_valid_config()
{
    std::cout << "hello world";
    return {
        {"video_input_dir", "video_data"},
        {"png_output_dir", "results/png_data"},
        {"fits_output_dir", "results/FITS"},
        {"date_string", "20261110UT"},
        {"filters", json::array({"620CH4", "647NH3", "656HIA", "632OI", "685NIR", "550GRN", "450BLU", "889CH4"})},
        {"log_file", "results/LogFile.txt"},
        {"run_sharpening", true},
        {
            "video_config",
            {{"default", {{"stack_percentage", 0.25}, {"sharpening", "default"}}},
             {"889CH4", {{"sharpening", "coarse"}, {"stack_percentage", 0.5}}},
             {"647NH3", {{"sharpening", "coarse"}}}},
        }};
}

TEST(Config, ParsesFilters)
{
    SharpeningMap expected_default_map = {{2, 6.0}, {3, 5.0}, {4, 2.0}};
    SharpeningMap expected_coarse_map = {{3, 3.0}, {4, 2.0}};
    std::vector<std::string> expected_filters = {"620CH4", "647NH3", "656HIA", "632OI", "685NIR", "550GRN", "450BLU", "889CH4"};
    json data = make_valid_config();
    Config config = Config::from_json(data);
    EXPECT_EQ(config.filters, expected_filters);
    EXPECT_EQ(config.run_sharpening, true);
    EXPECT_EQ(config.select_config["889CH4"], 0.5);
    EXPECT_EQ(config.select_config["default"], 0.25);
    EXPECT_EQ(config.select_config.find("647NH3"), config.select_config.end());
    // EXPECT_EQ(config.select_config["647NH3"], 0.25);
    EXPECT_EQ(config.filter_sharpen_configs["default"].level_sharpenings, expected_default_map);
    EXPECT_EQ(config.filter_sharpen_configs["889CH4"].level_sharpenings, expected_coarse_map);
}

TEST(Config, missingFilterConfig)
{
    json data = make_valid_config();
    data["video_config"].erase("default");
    // std::cout << data;
    EXPECT_ANY_THROW(Config::from_json(data));
}

TEST(Config, StackAboveRange)
{
    json data = make_valid_config();
    data["video_config"]["889CH4"]["stack_percentage"] = 5;
    EXPECT_ANY_THROW(Config::from_json(data));
}

TEST(Config, StackBelowRange)
{
    json data = make_valid_config();
    data["video_config"]["889CH4"]["stack_percentage"] = -1;
    EXPECT_ANY_THROW(Config::from_json(data));
}

TEST(Config, MissingVideoInputDir)
{
    json data = make_valid_config();
    data.erase("video_input_dir");

    EXPECT_ANY_THROW(Config::from_json(data));
}

TEST(Config, MissingPngOutputDir)
{
    json data = make_valid_config();
    data.erase("png_output_dir");

    EXPECT_ANY_THROW(Config::from_json(data));
}

TEST(Config, MissingDateString)
{
    json data = make_valid_config();
    data.erase("date_string");

    EXPECT_ANY_THROW(Config::from_json(data));
}

TEST(Config, MissingFilters)
{
    json data = make_valid_config();
    data.erase("filters");

    EXPECT_ANY_THROW(Config::from_json(data));
}

TEST(Config, MissingLogFile)
{
    json data = make_valid_config();
    data.erase("log_file");

    EXPECT_ANY_THROW(Config::from_json(data));
}

TEST(Config, MissingVideoConfig)
{
    json data = make_valid_config();
    data.erase("video_config");

    EXPECT_ANY_THROW(Config::from_json(data));
}

// TEST(Config, LevelAboveRange)
// {
//     // test with 6
//     json data = make_valid_config();
//     data["889CH4"]["stack_percentage"] = 6;
//     Config config = Config::from_json(data);
//     EXPECT_THROW(Config::from_json(data), std::runtime_error);
// }

// TEST(Config, LevelBelowRange)
// {
//     // test with -1
// }

TEST(Config, NoFilters)
{
    json data = make_valid_config();
    data["filters"] = {};
    EXPECT_ANY_THROW(Config::from_json(data));
}