#pragma once

#include <cstddef>
#include <string>
#include <vector>

namespace dsfgdl {

struct LevelSection {
    std::size_t index;
    double startX;
    double endX;
    std::size_t objectCount;
};

struct LevelAnalysis {
    std::size_t objectCount;
    double startX;
    double endX;
    double startY;
    double endY;
    std::vector<LevelSection> sections;
    std::vector<std::string> warnings;
};

struct LevelProject {
    std::string levelName;
    std::string style;
    std::string sourceData;
    LevelAnalysis analysis;
};

bool createProject(
    std::string const& levelName,
    std::string const& style,
    std::string const& sourceData,
    LevelProject& project,
    std::string& error
);

bool serializeGdlvlPlist(
    LevelProject const& project,
    std::string const& compressedLevelData,
    std::string& plist,
    std::string& error
);

}
