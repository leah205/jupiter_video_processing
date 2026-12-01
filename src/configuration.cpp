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
    config.run_sharpening = config_data.contains("run_sharpening") ? config_data["run_sharpening"].get<bool>() : false;
    config.filters = config_data["filters"].get<std::vector<std::string>>();
    json video_config = config_data["video_config"];

    if (!config_data.is_object())
        throw std::runtime_error("Configuration must be a JSON object");

    if (!config_data.contains("filters") || !config_data["filters"].is_array())
        throw std::runtime_error("'filters' must be an array");

    if (!config_data.contains("video_config") || !config_data["video_config"].is_object())
        throw std::runtime_error("'video_config' must be an object");

    std::vector<std::string> expected_str_keys = {"video_input_dir", "png_output_dir", "date_string", "log_file"};
    for (auto &s_key : expected_str_keys)
    {
        if (!config_data.contains(s_key))
        {
            throw std::runtime_error("please specify string value for key: " + s_key);
        }
    }

    std::cout << "yoohoo";
    if (!video_config.contains("default"))
    {
        std::cout << "no default";
        for (const auto &filter : config.filters)
        {
            if (!video_config.contains(filter))
            {
                std::cout << filter;
                throw std::runtime_error("specify a configuration value for all filters, or add a default configuration");
            }
        }
    }

    for (auto &[filter, filter_config] : video_config.items())
    {

        if (filter != "default" && (std::find(config.filters.begin(), config.filters.end(), filter) == config.filters.end()))
        {
            continue;
        }

        if (filter_config.contains("stack_percentage"))
        {
            const auto &value = filter_config["stack_percentage"];

            if (!value.is_number())
                throw std::runtime_error("stack_percentage must be a number");
            float select_per = filter_config["stack_percentage"].get<float>();
            if (!std::isfinite(select_per) || select_per < 0.0f || select_per > 1.0f)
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
            validate_sharpen_config(sharpen_config);
            config.filter_sharpen_configs.insert_or_assign(filter, sharpen_config);
        }
    };
    return config;
}