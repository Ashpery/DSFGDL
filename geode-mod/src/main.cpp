#include <Geode/Geode.hpp>
#include <Geode/modify/EditorUI.hpp>
#include <Geode/ui/Popup.hpp>
#include <Geode/utils/coro.hpp>
#include <Geode/utils/file.hpp>
#include <Geode/cocos/support/zip_support/ZipUtils.h>

#include "LevelPipeline.hpp"

#include <chrono>
#include <cctype>
#include <string>
#include <utility>

using namespace geode::prelude;

class DSFGDLWorkspace final : public Popup {
protected:
    CCLabelBMFont* m_statusLabel = nullptr;
    dsfgdl::LevelProject m_project;
    std::size_t m_sectionIndex = 0;
    std::string m_validationError;

    bool init(std::string levelName, std::string levelData) {
        if (!Popup::init(360.f, 230.f)) {
            return false;
        }

        this->setTitle("DSFGDL");

        auto subtitle = CCLabelBMFont::create("DECORATION WORKSPACE", "goldFont.fnt");
        subtitle->setScale(0.30f);
        subtitle->setPosition({180.f, 180.f});
        m_mainLayer->addChild(subtitle);

        // Main message area
        auto panel = CCLayerColor::create({22, 27, 42, 245});
        panel->setContentSize({318.f, 92.f});
        panel->setPosition({21.f, 72.f});
        m_mainLayer->addChild(panel);

        auto panelAccent = CCLayerColor::create({70, 174, 255, 255});
        panelAccent->setContentSize({3.f, 92.f});
        panelAccent->setPosition({21.f, 72.f});
        m_mainLayer->addChild(panelAccent);

        std::string error;
        auto style = Mod::get()->getSettingValue<std::string>("default-style");
        auto ready = dsfgdl::createProject(levelName, style, levelData, m_project, error);
        m_statusLabel = CCLabelBMFont::create("", "bigFont.fnt");
        m_statusLabel->setScale(0.34f);
        m_statusLabel->setAnchorPoint({0.5f, 0.5f});
        m_statusLabel->setPosition({180.f, 118.f});
        m_mainLayer->addChild(m_statusLabel);
        if (ready) {
            setStatus(fmt::format(
                "Loaded {} objects across {} sections.",
                m_project.analysis.objectCount,
                m_project.analysis.sections.size()
            ));
        } else {
            m_validationError = error;
            log::warn("DSFGDL: level validation failed: {}", error);
            setStatus("Level validation failed. See Geode log.");
        }

        auto menu = CCMenu::create();
        menu->setPosition({0.f, 0.f});
        m_mainLayer->addChild(menu);

        const char* labels[] = {"Analyze", "Sections", "Review", "Save .gdlvl"};
        const float positions[] = {62.f, 141.f, 220.f, 299.f};

        for (int i = 0; i < 4; ++i) {
            auto sprite = ButtonSprite::create(labels[i]);
            if (!sprite) continue;
            sprite->setScale(0.54f);

            auto item = CCMenuItemSpriteExtra::create(
                sprite,
                this,
                menu_selector(DSFGDLWorkspace::onSection)
            );
            item->setTag(i);
            item->setPosition({positions[i], 43.f});
            menu->addChild(item);
        }

        auto styleLabel = CCLabelBMFont::create(
            fmt::format("STYLE: {}", style).c_str(),
            "bigFont.fnt"
        );
        styleLabel->setScale(0.30f);
        styleLabel->setPosition({180.f, 18.f});
        m_mainLayer->addChild(styleLabel);

        return true;
    }

    void setStatus(std::string const& text) {
        if (m_statusLabel) {
            m_statusLabel->setString(text.c_str());
        }
    }

    void onSection(CCObject* sender) {
        if (!m_validationError.empty()) {
            FLAlertLayer::create(
                "Level validation failed",
                m_validationError,
                "OK"
            )->show();
            return;
        }

        if (m_project.sourceData.empty() || m_project.analysis.objectCount == 0) {
            setStatus("Open a valid level in the editor before using the pipeline.");
            return;
        }

        auto item = static_cast<CCMenuItem*>(sender);
        switch (item->getTag()) {
            case 0: {
                auto const& result = m_project.analysis;
                setStatus(fmt::format(
                    "{} objects | X {:.0f}-{:.0f} | Y {:.0f}-{:.0f}",
                    result.objectCount,
                    result.startX,
                    result.endX,
                    result.startY,
                    result.endY
                ));
                break;
            }
            case 1: {
                auto const& sections = m_project.analysis.sections;
                if (sections.empty()) {
                    setStatus("Sectioning produced no sections.");
                    break;
                }
                auto const& section = sections[m_sectionIndex];
                setStatus(fmt::format(
                    "Section {}/{}: {} objects, X {:.0f}-{:.0f}.",
                    section.index,
                    sections.size(),
                    section.objectCount,
                    section.startX,
                    section.endX
                ));
                m_sectionIndex = (m_sectionIndex + 1) % sections.size();
                break;
            }
            case 2:
                if (m_project.analysis.warnings.empty()) {
                    setStatus("Review passed: level data and section bounds are valid.");
                } else {
                    setStatus(fmt::format(
                        "Review found {} warning(s): {}",
                        m_project.analysis.warnings.size(),
                        m_project.analysis.warnings.front()
                    ));
                }
                break;
            case 3: {
                auto safeName = m_project.levelName;
                for (auto& ch : safeName) {
                    auto const byte = static_cast<unsigned char>(ch);
                    if (!std::isalnum(byte) && ch != '-' && ch != '_') {
                        ch = '-';
                    }
                }
                if (safeName.size() > 64) {
                    safeName.resize(64);
                }
                if (safeName.empty()) {
                    safeName = "level";
                }
                auto timestamp = std::chrono::duration_cast<std::chrono::milliseconds>(
                    std::chrono::system_clock::now().time_since_epoch()
                ).count();
                auto filename = fmt::format(
                    "DSFGDL-{}-{}.gdlvl",
                    safeName,
                    timestamp
                );
                auto compressedLevel = cocos2d::ZipUtils::compressString(
                    m_project.sourceData,
                    false,
                    -1,
                    0
                );
                std::string plist;
                std::string exportError;
                if (compressedLevel.empty() || !compressedLevel.starts_with("H4sI")) {
                    log::error("DSFGDL: failed to gzip level data for export");
                    setStatus("Export failed while compressing level data.");
                    break;
                }
                if (!dsfgdl::serializeGdlvlPlist(
                    m_project,
                    compressedLevel,
                    plist,
                    exportError
                )) {
                    log::error("DSFGDL: failed to create .gdlvl plist: {}", exportError);
                    setStatus("Export failed while preparing level metadata.");
                    break;
                }

                auto compressedFile = cocos2d::ZipUtils::compressString(plist, false, -1, 0);
                if (compressedFile.empty() || !compressedFile.starts_with("H4sI")) {
                    log::error("DSFGDL: failed to gzip .gdlvl plist for export");
                    setStatus("Export failed while compressing the .gdlvl file.");
                    break;
                }

                utils::file::FilePickOptions options;
                options.defaultPath = filename;
                options.filters.push_back({
                    "Geometry Dash level",
                    {"*.gdlvl"},
                });

                auto self = Ref(this);
                geode::utils::coro::spawn << [
                    self,
                    contents = std::move(compressedFile),
                    options = std::move(options)
                ]() mutable -> arc::Future<void> {
                    auto picked = co_await utils::file::pick(
                        utils::file::PickMode::SaveFile,
                        std::move(options)
                    );
                    if (picked.isErr()) {
                        log::error(
                            "DSFGDL: failed to open save picker: {}",
                            picked.unwrapErr()
                        );
                        queueInMainThread([self] {
                            self->setStatus("Save picker failed. See the Geode log.");
                        });
                        co_return;
                    }

                    auto path = picked.unwrap();
                    if (!path) {
                        queueInMainThread([self] {
                            self->setStatus("Export cancelled.");
                        });
                        co_return;
                    }

                    auto result = utils::file::writeString(*path, contents);
                    if (result.isErr()) {
                        log::error(
                            "DSFGDL: failed to save .gdlvl file: {}",
                            result.unwrapErr()
                        );
                        queueInMainThread([self] {
                            self->setStatus("Save failed. See the Geode log.");
                        });
                    } else {
                        queueInMainThread([self] {
                            self->setStatus("Level exported to the selected location.");
                        });
                    }
                };
                break;
            }
        }
    }

public:
    static DSFGDLWorkspace* create(std::string levelName, std::string levelData) {
        auto ret = new DSFGDLWorkspace();
        if (ret->init(std::move(levelName), std::move(levelData))) {
            ret->autorelease();
            return ret;
        }
        delete ret;
        return nullptr;
    }
};

class $modify(DSFGDL_EditorUI, EditorUI) {
    bool init(LevelEditorLayer* levelEditorLayer) {
        if (!EditorUI::init(levelEditorLayer)) {
            return false;
        }

        if (!Mod::get()->getSettingValue<bool>("show-editor-button")) {
            return true;
        }

        auto buttonSprite = ButtonSprite::create("DSFGDL");
        if (!buttonSprite) {
            log::error("DSFGDL: failed to create editor button sprite");
            return true;
        }

        auto button = CCMenuItemSpriteExtra::create(
            buttonSprite,
            this,
            menu_selector(DSFGDL_EditorUI::onDSFGDLButton)
        );

        auto menu = CCMenu::create();
        if (!menu || !button) {
            log::error("DSFGDL: failed to create editor menu");
            return true;
        }

        menu->addChild(button);
        menu->setID("dsfgdl-editor-menu"_spr);

        auto winSize = CCDirector::sharedDirector()->getWinSize();
        menu->setPosition({winSize.width - 48.f, winSize.height - 38.f});

        if (Mod::get()->getSettingValue<bool>("compact-editor-button")) {
            button->setScale(0.62f);
        } else {
            button->setScale(0.78f);
        }

        this->addChild(menu, 1000);
        return true;
    }

    void onDSFGDLButton(CCObject*) {
        auto level = m_editorLayer ? m_editorLayer->m_level : nullptr;
        if (!level) {
            FLAlertLayer::create(
                "DSFGDL",
                "No level is currently open in the editor.",
                "OK"
            )->show();
            return;
        }

        auto levelData = cocos2d::ZipUtils::decompressString(
            level->m_levelString,
            true,
            0
        );
        if (levelData.empty()) {
            log::error(
                "DSFGDL: failed to decompress stored editor level data ({} bytes)",
                level->m_levelString.size()
            );
            FLAlertLayer::create(
                "DSFGDL",
                "Could not decompress the level data. Reopen the level and try again.",
                "OK"
            )->show();
            return;
        }

        if (auto popup = DSFGDLWorkspace::create(
            level->m_levelName.c_str(),
            std::move(levelData)
        )) {
            popup->show();
        } else {
            FLAlertLayer::create(
                "DSFGDL",
                "The DSFGDL workspace could not be opened.",
                "OK"
            )->show();
        }
    }
};
