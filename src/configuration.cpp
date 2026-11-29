#include "configuration.h"

static SharpenPreset get_sharpen_preset(std::string_view string_preset)
{

    if (string_preset == "default")
    {
        return SharpenPreset::DEFAULT;
    }
    else if (string_preset == "coarse")
    {
        return SharpenPreset::COARSE;
    }
    else
    {
        PLOG_WARNING << std::string{string_preset} << " is not a valid sharpening configuration. Using default instead";
        return SharpenPreset::DEFAULT;
    }
}

Config Config::from_json(json config_data)
{
    Config config;
    std::vector<std::string> s_filters = config_data["filters"].get<std::vector<std::string>>();
    bool s_run_sharpening = config_data.contains("run_sharpening") ? config_data["run_sharpening"].get<bool>() : false;
    config.run_sharpening = s_run_sharpening;
    config.filters = s_filters;

    for (auto &[filter, filter_config] : config_data["video_config"].items())
    {
        if (filter != "default" && (std::find(config.filters.begin(), config.filters.end(), filter) == config.filters.end()))
        {
            continue;
        }

        if (filter_config.contains("stack_percentage"))
        {
            float select_per = filter_config["stack_percentage"].get<float>();
            if (select_per < 0 || select_per > 1)
            {
                throw std::runtime_error("stack percentage must be between 0 and 1");
            }
            config.select_config[filter] = select_per;
        }
        if (filter_config.contains("sharpening"))
        {
            SharpenPreset preset = get_sharpen_preset(filter_config["sharpening"].get<std::string>());
            SharpeningMap sharpen_map = preset_map.at(preset);
            SharpeningConfig sharpen_config{.level_sharpenings = sharpen_map};
            WaveletSharpener sharpener{sharpen_config};
            config.filter_sharpeners.insert_or_assign(filter, sharpener);
        }
    };
    return config;
}