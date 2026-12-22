#include <Geode/Geode.hpp>
#include <Geode/modify/EditorUI.hpp>
#include <Geode/ui/Popup.hpp>

using namespace geode::prelude;

namespace {
    struct ChangelogEntry {
        const char* version;
        const char* notes;
    };

    constexpr ChangelogEntry kChangelog[] = {
        {
            "0.2.2",
            "- Added an in-game changelog.\n"
            "- Added version-by-version navigation."
        },
        {
            "0.2.1",
            "- Refined the editor button and\n"
            "  workspace presentation."
        },
        {
            "0.2.0",
            "- Added the DSFGDL workspace with\n"
            "  Overview, Designer, Critic, and\n"
            "  Export sections.\n"
            "- Added editor button and decoration\n"
            "  style settings."
        },
        {
            "0.1.0",
            "- Added the first DSFGDL button to the\n"
            "  Geometry Dash editor."
        }
    };

    constexpr size_t kChangelogCount = sizeof(kChangelog) / sizeof(kChangelog[0]);
}

class DSFGDLChangelog final : public Popup {
protected:
    CCLabelBMFont* m_versionLabel = nullptr;
    CCLabelBMFont* m_notesLabel = nullptr;
    CCMenuItemSpriteExtra* m_olderButton = nullptr;
    CCMenuItemSpriteExtra* m_newerButton = nullptr;
    size_t m_entryIndex = 0;

    bool init() {
        if (!Popup::init(360.f, 230.f)) {
            return false;
        }

        this->setTitle("Changelog");

        m_versionLabel = CCLabelBMFont::create("", "goldFont.fnt");
        m_versionLabel->setScale(0.42f);
        m_versionLabel->setPosition({180.f, 177.f});
        m_mainLayer->addChild(m_versionLabel);

        auto panel = CCLayerColor::create({22, 27, 42, 245});
        panel->setContentSize({318.f, 92.f});
        panel->setPosition({21.f, 70.f});
        m_mainLayer->addChild(panel);

        auto panelAccent = CCLayerColor::create({70, 174, 255, 255});
        panelAccent->setContentSize({3.f, 92.f});
        panelAccent->setPosition({21.f, 70.f});
        m_mainLayer->addChild(panelAccent);

        m_notesLabel = CCLabelBMFont::create("", "bigFont.fnt");
        m_notesLabel->setScale(0.33f);
        m_notesLabel->setAnchorPoint({0.5f, 0.5f});
        m_notesLabel->setPosition({180.f, 116.f});
        m_mainLayer->addChild(m_notesLabel);

        auto menu = CCMenu::create();
        menu->setPosition({0.f, 0.f});
        m_mainLayer->addChild(menu);

        auto olderSprite = ButtonSprite::create("Older");
        if (!olderSprite) {
            return false;
        }
        m_olderButton = CCMenuItemSpriteExtra::create(
            olderSprite,
            this,
            menu_selector(DSFGDLChangelog::onNavigate)
        );
        m_olderButton->setTag(0);
        m_olderButton->setScale(0.55f);
        m_olderButton->setPosition({110.f, 34.f});
        menu->addChild(m_olderButton);

        auto newerSprite = ButtonSprite::create("Newer");
        if (!newerSprite) {
            return false;
        }
        m_newerButton = CCMenuItemSpriteExtra::create(
            newerSprite,
            this,
            menu_selector(DSFGDLChangelog::onNavigate)
        );
        m_newerButton->setTag(1);
        m_newerButton->setScale(0.55f);
        m_newerButton->setPosition({250.f, 34.f});
        menu->addChild(m_newerButton);

        refreshEntry();
        return true;
    }

    void refreshEntry() {
        auto const& entry = kChangelog[m_entryIndex];
        m_versionLabel->setString(fmt::format("Version {}", entry.version).c_str());
        m_notesLabel->setString(entry.notes);
        m_olderButton->setVisible(m_entryIndex + 1 < kChangelogCount);
        m_newerButton->setVisible(m_entryIndex > 0);
    }

    void onNavigate(CCObject* sender) {
        auto item = static_cast<CCMenuItem*>(sender);
        if (item->getTag() == 0 && m_entryIndex + 1 < kChangelogCount) {
            ++m_entryIndex;
        } else if (item->getTag() == 1 && m_entryIndex > 0) {
            --m_entryIndex;
        }
        refreshEntry();
    }

public:
    static DSFGDLChangelog* create() {
        auto ret = new DSFGDLChangelog();
        if (ret->init()) {
            ret->autorelease();
            return ret;
        }
        delete ret;
        return nullptr;
    }
};

class DSFGDLWorkspace final : public Popup {
protected:
    CCLabelBMFont* m_statusLabel = nullptr;

    bool init() {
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

        m_statusLabel = CCLabelBMFont::create(
            "Ready. Choose a section.",
            "bigFont.fnt"
        );
        m_statusLabel->setScale(0.34f);
        m_statusLabel->setAnchorPoint({0.5f, 0.5f});
        m_statusLabel->setPosition({180.f, 118.f});
        m_mainLayer->addChild(m_statusLabel);

        auto menu = CCMenu::create();
        menu->setPosition({0.f, 0.f});
        m_mainLayer->addChild(menu);

        const char* labels[] = {"Overview", "Designer", "Critic", "Export"};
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

        auto changelogSprite = ButtonSprite::create("Changelog");
        if (changelogSprite) {
            changelogSprite->setScale(0.40f);
            auto changelogItem = CCMenuItemSpriteExtra::create(
                changelogSprite,
                this,
                menu_selector(DSFGDLWorkspace::onSection)
            );
            changelogItem->setTag(4);
            changelogItem->setPosition({310.f, 18.f});
            menu->addChild(changelogItem);
        }

        auto style = Mod::get()->getSettingValue<std::string>("default-style");
        auto styleLabel = CCLabelBMFont::create(
            fmt::format("STYLE: {}", style).c_str(),
            "bigFont.fnt"
        );
        styleLabel->setScale(0.30f);
        styleLabel->setPosition({180.f, 18.f});
        m_mainLayer->addChild(styleLabel);

        return true;
    }

    void onSection(CCObject* sender) {
        auto item = static_cast<CCMenuItem*>(sender);
        switch (item->getTag()) {
            case 0:
                m_statusLabel->setString("Overview: workspace ready.");
                break;
            case 1:
                m_statusLabel->setString("Designer: decoration tools coming next.");
                break;
            case 2:
                m_statusLabel->setString("Critic: preview review coming next.");
                break;
            case 3:
                m_statusLabel->setString("Export: level export coming next.");
                break;
            case 4:
                if (auto popup = DSFGDLChangelog::create()) {
                    popup->show();
                }
                break;
        }
    }

public:
    static DSFGDLWorkspace* create() {
        auto ret = new DSFGDLWorkspace();
        if (ret->init()) {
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
        if (auto popup = DSFGDLWorkspace::create()) {
            popup->show();
        }
    }
};
