#include "../src/LevelPipeline.hpp"

#include <cassert>
#include <fstream>
#include <iostream>
#include <iterator>
#include <string>

int main(int argc, char** argv) {
    dsfgdl::LevelProject project;
    std::string error;
    auto source =
        "kS38,1_1_2_100_3_10_11_255|"
        "1_2_2_1100_3_-10_11_255|"
        "1_3_2_2100_3_5_11_255";

    assert(dsfgdl::createProject("A \"<&' test>\"", "Modern Glow", source, project, error));
    assert(error.empty());
    assert(project.analysis.objectCount == 3);
    assert(project.analysis.startX == 100);
    assert(project.analysis.endX == 2100);
    assert(project.analysis.startY == -10);
    assert(project.analysis.endY == 10);
    assert(project.analysis.sections.size() == 3);
    assert(project.analysis.sections[0].objectCount == 1);
    assert(project.sourceData == source);
    std::string plist;
    assert(dsfgdl::serializeGdlvlPlist(project, "H4sI_inner_data", plist, error));
    assert(plist.starts_with("<?xml version=\"1.0\"?><plist version=\"1.0\" gjver=\"2.0\">"));
    assert(plist.find("<k>k2</k><s>A &quot;&lt;&amp;&apos; test&gt;&quot;</s>") != std::string::npos);
    assert(plist.find("<k>k4</k><s>H4sI_inner_data</s>") != std::string::npos);
    assert(!dsfgdl::serializeGdlvlPlist(project, "", plist, error));
    assert(!error.empty());
    assert(dsfgdl::createProject(
        std::string("bad\x01name", 8),
        "Modern Glow",
        source,
        project,
        error
    ));
    assert(!dsfgdl::serializeGdlvlPlist(project, "H4sI_inner_data", plist, error));
    assert(!error.empty());

    auto mixedSource =
        "kS38,1_1_2_100_3_10_11_255|"
        ",kA13,0,kA15,0;"
        "1,2,2,1100,3,-10,11,255";
    assert(dsfgdl::createProject(
        "mixed formats",
        "Modern Glow",
        mixedSource,
        project,
        error
    ));
    assert(project.analysis.objectCount == 2);
    assert(project.analysis.startX == 100);
    assert(project.analysis.endX == 1100);
    assert(project.analysis.sections.size() == 2);

    assert(dsfgdl::serializeGdlvlPlist(project, "H4sI_mixed_data", plist, error));
    assert(plist.find("<k>k2</k><s>mixed formats</s>") != std::string::npos);
    assert(plist.find("<k>k4</k><s>H4sI_mixed_data</s>") != std::string::npos);

    assert(!dsfgdl::createProject("broken", "Modern Glow", "kSx,1_1_2_0_3_0", project, error));
    assert(!error.empty());
    assert(!dsfgdl::createProject("broken", "Modern Glow", "kS38,1_1_2_nan_3_0", project, error));
    assert(!dsfgdl::createProject("empty", "Modern Glow", "", project, error));
    assert(!dsfgdl::createProject("bad style", "Unknown", source, project, error));
    assert(!dsfgdl::createProject(
        "bad object ID",
        "Modern Glow",
        "kS38,1_1.5_2_0_3_0",
        project,
        error
    ));
    assert(!dsfgdl::createProject(
        "negative object ID",
        "Modern Glow",
        "kS38,1_-1_2_0_3_0",
        project,
        error
    ));
    assert(!dsfgdl::createProject(
        "trailing field separator",
        "Modern Glow",
        "kS38,1_1_2_0_3_0_",
        project,
        error
    ));
    assert(!dsfgdl::createProject(
        "out of range",
        "Modern Glow",
        "kS38,1_1_2_0_3_0|1_2_2_10000000_3_0",
        project,
        error
    ));

    assert(dsfgdl::createProject(
        "single section",
        "Artistic",
        "kS38,1_1_2_4_3_8_11_255|",
        project,
        error
    ));
    assert(project.analysis.sections.size() == 1);
    assert(project.analysis.warnings.size() == 1);

    if (argc == 3) {
        std::ifstream input(argv[1], std::ios::binary);
        std::ifstream compressedInput(argv[2], std::ios::binary);
        assert(input && compressedInput);
        std::string sample{
            std::istreambuf_iterator<char>(input),
            std::istreambuf_iterator<char>()
        };
        std::string compressedLevel{
            std::istreambuf_iterator<char>(compressedInput),
            std::istreambuf_iterator<char>()
        };
        if (!dsfgdl::createProject("Sample level", "Modern Glow", sample, project, error)) {
            std::cerr << error << '\n';
            return 1;
        }
        assert(project.analysis.objectCount > 0);
        if (!dsfgdl::serializeGdlvlPlist(project, compressedLevel, plist, error)) {
            std::cerr << error << '\n';
            return 1;
        }
        std::cout << plist;
    }
}
