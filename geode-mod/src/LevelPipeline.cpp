#include "LevelPipeline.hpp"

#include <algorithm>
#include <charconv>
#include <cmath>
#include <string_view>
#include <utility>

namespace dsfgdl {
namespace {

constexpr std::size_t kMaxLevelStringSize = 32 * 1024 * 1024;
constexpr std::size_t kMaxObjectCount = 500'000;
constexpr std::size_t kMaxSectionCount = 10'000;
constexpr double kSectionWidth = 1000.0;

struct ObjectPosition {
    double x;
    double y;
};

bool parseNumber(std::string_view text, double& value) {
    if (text.empty()) {
        return false;
    }

    auto result = std::from_chars(text.data(), text.data() + text.size(), value);
    return result.ec == std::errc{} &&
        result.ptr == text.data() + text.size() &&
        std::isfinite(value);
}

bool parseObject(std::string_view text, char delimiter, ObjectPosition& position) {
    std::string_view objectId;
    std::string_view x;
    std::string_view y;
    std::size_t cursor = 0;
    while (cursor < text.size()) {
        auto keyEnd = text.find(delimiter, cursor);
        if (keyEnd == std::string_view::npos || keyEnd == cursor) {
            return false;
        }
        auto key = text.substr(cursor, keyEnd - cursor);
        cursor = keyEnd + 1;
        auto valueEnd = text.find(delimiter, cursor);
        if (valueEnd == cursor) {
            return false;
        }
        if (valueEnd == std::string_view::npos) {
            valueEnd = text.size();
        }
        if (valueEnd != text.size() && valueEnd + 1 == text.size()) {
            return false;
        }
        auto value = text.substr(cursor, valueEnd - cursor);
        auto* target = key == "1" ? &objectId : key == "2" ? &x : key == "3" ? &y : nullptr;
        if (target) {
            if (!target->empty()) {
                return false;
            }
            *target = value;
        }
        cursor = valueEnd == text.size() ? text.size() : valueEnd + 1;
    }

    double parsedObjectId = 0;
    return !objectId.empty() &&
        !x.empty() &&
        !y.empty() &&
        parseNumber(objectId, parsedObjectId) &&
        parsedObjectId >= 0 &&
        std::floor(parsedObjectId) == parsedObjectId &&
        parseNumber(x, position.x) &&
        parseNumber(y, position.y);
}

bool escapeXml(std::string_view value, std::string& escaped, std::string& error) {
    escaped.clear();
    escaped.reserve(value.size());
    for (unsigned char ch : value) {
        switch (ch) {
            case '&':
                escaped += "&amp;";
                break;
            case '<':
                escaped += "&lt;";
                break;
            case '>':
                escaped += "&gt;";
                break;
            case '"':
                escaped += "&quot;";
                break;
            case '\'':
                escaped += "&apos;";
                break;
            default:
                if (ch < 0x20 && ch != '\t' && ch != '\n' && ch != '\r') {
                    error = "The level name contains a character that is not valid in XML.";
                    return false;
                }
                escaped += static_cast<char>(ch);
        }
    }
    return true;
}

}

bool createProject(
    std::string const& levelName,
    std::string const& style,
    std::string const& sourceData,
    LevelProject& project,
    std::string& error
) {
    if (style != "Modern Glow" &&
        style != "Extreme Demon" &&
        style != "Artistic" &&
        style != "Detailed Tech") {
        error = "The selected decoration style is not supported.";
        return false;
    }
    if (sourceData.empty()) {
        error = "The open level has no serialized object data.";
        return false;
    }
    if (sourceData.size() > kMaxLevelStringSize) {
        error = "The level data is larger than the supported 32 MiB limit.";
        return false;
    }

    std::string_view objectData(sourceData);
    if (objectData.starts_with("kS")) {
        auto headerEnd = objectData.find(',');
        if (headerEnd == std::string_view::npos || headerEnd < 3) {
            error = "The level data has an invalid Geometry Dash format header.";
            return false;
        }
        for (std::size_t i = 2; i < headerEnd; ++i) {
            if (objectData[i] < '0' || objectData[i] > '9') {
                error = "The level data has an invalid Geometry Dash format header.";
                return false;
            }
        }
        objectData.remove_prefix(headerEnd + 1);
    }
    if (objectData.empty()) {
        error = "The level contains no serialized objects.";
        return false;
    }

    std::vector<ObjectPosition> objects;
    objects.reserve(std::min<std::size_t>(sourceData.size() / 24, kMaxObjectCount));
    auto appendRecords = [&](std::string_view records, char recordSeparator, char fieldSeparator) {
        std::size_t start = 0;
        while (start < records.size()) {
            auto end = records.find(recordSeparator, start);
            if (end == std::string_view::npos) {
                end = records.size();
            }
            auto record = records.substr(start, end - start);
            if (!record.empty()) {
                ObjectPosition position{};
                if (!parseObject(record, fieldSeparator, position)) {
                    error = "An object has malformed fields or missing numeric ID/X/Y values.";
                    return false;
                }
                objects.push_back(position);
                if (objects.size() > kMaxObjectCount) {
                    error = "The level exceeds the supported 500,000-object limit.";
                    return false;
                }
            }
            if (end == records.size()) {
                break;
            }
            start = end + 1;
        }
        return true;
    };

    auto metadataStart = objectData.find(",kA");
    auto modernData = objectData.substr(
        0,
        metadataStart == std::string_view::npos ? objectData.size() : metadataStart
    );
    auto hasModernObjects =
        modernData.find('_') != std::string_view::npos &&
        modernData.find(',') == std::string_view::npos;
    if (hasModernObjects && !appendRecords(modernData, '|', '_')) {
        return false;
    }

    std::string_view legacyData;
    if (metadataStart != std::string_view::npos) {
        auto metadataEnd = objectData.find(';', metadataStart);
        if (metadataEnd != std::string_view::npos) {
            legacyData = objectData.substr(metadataEnd + 1);
        }
    } else if (!hasModernObjects) {
        legacyData = objectData;
    }
    if (!legacyData.empty() && !appendRecords(legacyData, ';', ',')) {
        return false;
    }

    if (objects.empty()) {
        error = "The level contains no serialized objects.";
        return false;
    }

    auto minX = objects.front().x;
    auto maxX = objects.front().x;
    auto minY = objects.front().y;
    auto maxY = objects.front().y;
    for (auto const& object : objects) {
        minX = std::min(minX, object.x);
        maxX = std::max(maxX, object.x);
        minY = std::min(minY, object.y);
        maxY = std::max(maxY, object.y);
    }

    auto horizontalSpan = maxX - minX;
    if (!std::isfinite(horizontalSpan) ||
        horizontalSpan > static_cast<double>(kMaxSectionCount - 1) * kSectionWidth) {
        error = "The level spans too much distance to create safe sections.";
        return false;
    }
    auto sectionCount = static_cast<std::size_t>(
        std::floor(horizontalSpan / kSectionWidth)
    ) + 1;

    std::vector<std::size_t> sectionObjects(sectionCount, 0);
    for (auto const& object : objects) {
        auto index = static_cast<std::size_t>(
            std::floor((object.x - minX) / kSectionWidth)
        );
        ++sectionObjects[index];
    }

    LevelAnalysis analysis{
        objects.size(),
        minX,
        maxX,
        minY,
        maxY,
        {},
        {},
    };
    analysis.sections.reserve(sectionCount);
    for (std::size_t i = 0; i < sectionCount; ++i) {
        auto sectionStart = minX + static_cast<double>(i) * kSectionWidth;
        auto sectionEnd = std::min(sectionStart + kSectionWidth, maxX);
        analysis.sections.push_back({
            i + 1,
            sectionStart,
            sectionEnd,
            sectionObjects[i],
        });
    }
    if (maxX == minX) {
        analysis.warnings.emplace_back(
            "All objects share the same horizontal position; section boundaries are approximate."
        );
    }

    project = {
        levelName.empty() ? "Untitled level" : levelName,
        style,
        sourceData,
        std::move(analysis),
    };
    error.clear();
    return true;
}

bool serializeGdlvlPlist(
    LevelProject const& project,
    std::string const& compressedLevelData,
    std::string& plist,
    std::string& error
) {
    if (compressedLevelData.empty()) {
        error = "The compressed level data is empty.";
        return false;
    }

    std::string escapedName;
    if (!escapeXml(project.levelName, escapedName, error)) {
        return false;
    }
    std::string escapedLevelData;
    if (!escapeXml(compressedLevelData, escapedLevelData, error)) {
        return false;
    }

    plist =
        "<?xml version=\"1.0\"?><plist version=\"1.0\" gjver=\"2.0\"><dict>"
        "<k>kCEK</k><i>4</i>"
        "<k>k23</k><i>4</i>"
        "<k>k2</k><s>" + escapedName + "</s>"
        "<k>k3</k><s></s>"
        "<k>k4</k><s>" + escapedLevelData + "</s>"
        "<k>k5</k><s>DSFGDL</s>"
        "<k>k13</k><t/>"
        "<k>k21</k><i>2</i>"
        "<k>k16</k><i>1</i>"
        "<k>k80</k><i>0</i>"
        "<k>k50</k><i>51</i>"
        "</dict></plist>";
    error.clear();
    return true;
}

}
