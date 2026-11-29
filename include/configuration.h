#include "sharpen.h"
#include <map>
#include <plog/Log.h>

using nlohmann::json;
#include <nlohmann/json.hpp>

#ifndef CONFIG_H
#define CONFIG_H

enum class SharpenPreset
{
    DEFAULT,
    COARSE,
    COUNT
};

typedef struct Config
{
    inline static const std::map<SharpenPreset, SharpeningMap> preset_map = {
        {SharpenPreset::DEFAULT, {{2, 6.0}, {3, 5.0}, {4, 2.0}}},
        {SharpenPreset::COARSE, {{3, 3.0}, {4, 2.0}}}};

    std::map<std::string, float> select_config = {};
    std::map<std::string, SharpeningConfig> filter_sharpen_configs = {};
    std::vector<std::string>
        filters{};
    bool run_sharpening{};

    static Config from_json(json config_data);

} Config;

#endif