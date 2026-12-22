#include <Geode/Geode.hpp>
#include <Geode/modify/EditorUI.hpp>
#include <Geode/ui/Popup.hpp>

using namespace geode::prelude;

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
