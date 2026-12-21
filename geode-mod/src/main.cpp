#include <Geode/Geode.hpp>
#include <Geode/modify/EditorUI.hpp>

using namespace geode::prelude;

// First UI milestone: add a native Geometry Dash button to the level editor.
// The button opens a native GD alert while the real DSFGDL panels are developed.
class $modify(DSFGDL_EditorUI, EditorUI) {
    bool init(LevelEditorLayer* levelEditorLayer) {
        if (!EditorUI::init(levelEditorLayer)) {
            return false;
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

        // Keep the prototype control inside the editor's visible area.
        auto winSize = CCDirector::sharedDirector()->getWinSize();
        menu->setPosition({winSize.width - 58.f, winSize.height - 42.f});
        this->addChild(menu, 1000);

        return true;
    }

    void onDSFGDLButton(CCObject*) {
        FLAlertLayer::create(
            "DSFGDL",
            "The editor connection is active. The decoration workspace is the next UI milestone.",
            "OK"
        )->show();
    }
};
