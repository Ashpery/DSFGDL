#include <Geode/Geode.hpp>
#include <Geode/modify/EditorUI.hpp>
#include <Geode/ui/Popup.hpp>
#include <Geode/utils/async.hpp>
#include <Geode/utils/web.hpp>
#include <Geode/cocos/misc_nodes/CCRenderTexture.h>

#include <algorithm>
#include <cctype>
#include <cstdint>
#include <map>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

using namespace geode::prelude;

namespace {

std::string trimCopy(std::string_view sv) {
    size_t start = 0;
    while (start < sv.size() && std::isspace(static_cast<unsigned char>(sv[start]))) {
        ++start;
    }
    size_t end = sv.size();
    while (end > start && std::isspace(static_cast<unsigned char>(sv[end - 1]))) {
        --end;
    }
    return std::string(sv.substr(start, end - start));
}

Result<std::string> normalizeBackendUrl(std::string raw) {
    std::string url = trimCopy(raw);
    while (!url.empty() && url.back() == '/') {
        url.pop_back();
    }
    if (url.empty()) {
        return Err("Backend URL setting is empty.");
    }
    auto lowerStarts = [&](std::string_view prefix) {
        if (url.size() < prefix.size()) return false;
        for (size_t i = 0; i < prefix.size(); ++i) {
            if (std::tolower(static_cast<unsigned char>(url[i])) != prefix[i]) return false;
        }
        return true;
    };
    if (!lowerStarts("http://") && !lowerStarts("https://")) {
        return Err("Backend URL must start with http:// or https://");
    }
    auto schemePos = url.find("://");
    if (schemePos == std::string::npos || schemePos + 3 >= url.size()) {
        return Err("Backend URL is missing a host.");
    }
    return Ok(std::move(url));
}

std::string sanitizeFilename(std::string_view name) {
    std::string out;
    out.reserve(name.size());
    for (char ch : name) {
        unsigned char uch = static_cast<unsigned char>(ch);
        if (std::isalnum(uch) || ch == '-' || ch == '_' || ch == ' ') {
            out.push_back(ch == ' ' ? '_' : ch);
        }
    }
    return out.empty() ? std::string("level") : out;
}

Result<ByteVector> decodeBase64(std::string_view input) {
    static constexpr int8_t kDec[256] = {
        -1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,
        -1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,
        -1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,62,-1,-1,-1,63,
        52,53,54,55,56,57,58,59,60,61,-1,-1,-1,-1,-1,-1,
        -1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9,10,11,12,13,14,
        15,16,17,18,19,20,21,22,23,24,25,-1,-1,-1,-1,-1,
        -1,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,
        41,42,43,44,45,46,47,48,49,50,51,-1,-1,-1,-1,-1,
        -1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,
        -1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,
        -1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,
        -1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,
        -1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,
        -1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,
        -1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,
        -1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1
    };
    ByteVector out;
    uint32_t val = 0;
    int bits = -8;
    for (unsigned char c : input) {
        if (std::isspace(c)) continue;
        if (c == '=') break;
        int8_t d = kDec[c];
        if (d == -1) {
            return Err("Export payload contains invalid base64.");
        }
        val = (val << 6) + static_cast<uint32_t>(d);
        bits += 6;
        if (bits >= 0) {
            out.push_back(static_cast<uint8_t>((val >> bits) & 0xFF));
            bits -= 8;
        }
    }
    return Ok(std::move(out));
}

std::string extractBackendError(web::WebResponse const& res, std::string_view url) {
    if (res.cancelled()) {
        return "Request cancelled.";
    }
    if (res.code() <= 0) {
        auto errMsg = res.errorMessage();
        if (!errMsg.empty()) {
            return fmt::format("Cannot reach backend ({}): {}", url, errMsg);
        }
        return fmt::format("Cannot reach backend at {}. Is server.py running?", url);
    }
    if (auto jsonRes = res.json()) {
        auto const& json = jsonRes.unwrap();
        if (json.isObject() && json.contains("error")) {
            if (auto errStr = json["error"].asString()) {
                return fmt::format("Backend error (HTTP {}): {}", res.code(), errStr.unwrap());
            }
        }
    }
    auto body = res.string().unwrapOr("");
    if (body.size() > 180) {
        body = body.substr(0, 180) + "...";
    }
    if (body.empty()) {
        return fmt::format("Backend returned HTTP {}.", res.code());
    }
    return fmt::format("Backend HTTP {}: {}", res.code(), body);
}

Result<matjson::Value> parseBackendResult(web::WebResponse const& res, std::string_view url) {
    if (!res.ok()) {
        return Err(extractBackendError(res, url));
    }
    auto jsonRes = res.json();
    if (!jsonRes) {
        return Err("Backend returned invalid JSON.");
    }
    auto json = jsonRes.unwrap();
    if (!json.isObject()) {
        return Err("Backend response must be a JSON object.");
    }
    if (!json["ok"].asBool().unwrapOr(false)) {
        auto err = json["error"].asString().unwrapOr("Backend rejected request.");
        return Err(err);
    }
    if (!json.contains("result")) {
        return Err("Backend response is missing result field.");
    }
    return Ok(json["result"]);
}

} // namespace

class ScreenshotReviewPopup final : public Popup {
    std::function<void(bool)> m_decision;
    bool init(std::string const& imagePath, std::function<void(bool)> decision) {
        if (!Popup::init(400.f, 280.f)) return false;
        m_decision = std::move(decision);
        this->setTitle("Editor Screenshot Preview", "goldFont.fnt", 0.65f, 18.f);
        auto sprite = CCSprite::create(imagePath.c_str());
        if (!sprite) return false;
        auto imageSize = sprite->getContentSize();
        float scale = std::min(340.f / imageSize.width, 190.f / imageSize.height);
        sprite->setScale(scale);
        sprite->setPosition({200.f, 158.f});
        m_mainLayer->addChild(sprite);
        auto menu = CCMenu::create();
        menu->setPosition({0.f, 0.f});
        m_mainLayer->addChild(menu);
        auto continueSprite = ButtonSprite::create("Continue");
        auto denySprite = ButtonSprite::create("Deny");
        if (continueSprite) {
            continueSprite->setScale(0.65f);
            auto item = CCMenuItemSpriteExtra::create(continueSprite, this, menu_selector(ScreenshotReviewPopup::onContinue));
            item->setPosition({135.f, 42.f});
            menu->addChild(item);
        }
        if (denySprite) {
            denySprite->setScale(0.65f);
            auto item = CCMenuItemSpriteExtra::create(denySprite, this, menu_selector(ScreenshotReviewPopup::onDeny));
            item->setPosition({265.f, 42.f});
            menu->addChild(item);
        }
        return true;
    }
    void decide(bool approved) {
        if (m_decision) m_decision(approved);
        this->removeFromParentAndCleanup(true);
    }
    void onContinue(CCObject*) { this->decide(true); }
    void onDeny(CCObject*) { this->decide(false); }
public:
    static ScreenshotReviewPopup* create(std::string const& imagePath, std::function<void(bool)> decision) {
        auto ret = new ScreenshotReviewPopup();
        if (ret->init(imagePath, std::move(decision))) {
            ret->autorelease();
            return ret;
        }
        delete ret;
        return nullptr;
    }
};

class DSFGDLWorkspace final : public Popup {
protected:
    EditorUI* m_editorUI = nullptr;
    CCLabelBMFont* m_connectionLabel = nullptr;
    CCLabelBMFont* m_sectionLabel = nullptr;
    SimpleTextArea* m_statusArea = nullptr;
    TextInput* m_askInput = nullptr;

    async::TaskHolder<web::WebResponse> m_healthTask;
    async::TaskHolder<web::WebResponse> m_actionTask;
    async::TaskHolder<web::WebResponse> m_sessionTask;

    std::string m_levelName = "Untitled";
    int64_t m_levelObjectCount = 0;
    std::vector<matjson::Value> m_sections;
    size_t m_currentSection = 0;
    std::vector<int> m_usedGroups;
    std::vector<int> m_usedColorChannels;
    std::map<size_t, matjson::Value> m_sectionPlans;
    std::map<size_t, std::vector<std::string>> m_sectionSerializedObjects;
    bool m_backendOnline = false;
    bool m_isBusy = false;

    bool init(EditorUI* editorUI) {
        if (!Popup::init(400.f, 268.f)) {
            return false;
        }
        m_editorUI = editorUI;
        this->setTitle("DSFGDL", "goldFont.fnt", 0.65f, 18.f);

        m_connectionLabel = CCLabelBMFont::create("Backend: Checking...", "bigFont.fnt");
        m_connectionLabel->setScale(0.26f);
        m_connectionLabel->setColor({255, 220, 120});
        m_connectionLabel->setPosition({200.f, 225.f});
        m_mainLayer->addChild(m_connectionLabel);

        auto navMenu = CCMenu::create();
        navMenu->setPosition({0.f, 0.f});
        m_mainLayer->addChild(navMenu);

        auto prevSpr = ButtonSprite::create("<");
        if (prevSpr) {
            prevSpr->setScale(0.55f);
            auto prevBtn = CCMenuItemSpriteExtra::create(prevSpr, this, menu_selector(DSFGDLWorkspace::onPrevSection));
            prevBtn->setPosition({42.f, 203.f});
            navMenu->addChild(prevBtn);
        }

        m_sectionLabel = CCLabelBMFont::create("Section: Not analyzed", "bigFont.fnt");
        m_sectionLabel->setScale(0.29f);
        m_sectionLabel->setPosition({200.f, 203.f});
        m_mainLayer->addChild(m_sectionLabel);

        auto nextSpr = ButtonSprite::create(">");
        if (nextSpr) {
            nextSpr->setScale(0.55f);
            auto nextBtn = CCMenuItemSpriteExtra::create(nextSpr, this, menu_selector(DSFGDLWorkspace::onNextSection));
            nextBtn->setPosition({358.f, 203.f});
            navMenu->addChild(nextBtn);
        }

        // Keep the prompt field and its Send action together; Design is submitted here.
        m_askInput = TextInput::create(278.f, "Ask AI: describe decoration for this section...", "chatFont.fnt");
        m_askInput->setPosition({168.f, 174.f});
        m_askInput->setMaxCharCount(400);
        m_mainLayer->addChild(m_askInput);

        auto sendMenu = CCMenu::create();
        sendMenu->setPosition({0.f, 0.f});
        m_mainLayer->addChild(sendMenu);
        auto sendSprite = ButtonSprite::create("Send");
        if (sendSprite) {
            sendSprite->setScale(0.58f);
            auto sendButton = CCMenuItemSpriteExtra::create(
                sendSprite, this, menu_selector(DSFGDLWorkspace::onSendAskAI)
            );
            sendButton->setPosition({348.f, 174.f});
            sendMenu->addChild(sendButton);
        }

        auto panel = CCLayerColor::create({22, 27, 42, 245});
        panel->setContentSize({356.f, 82.f});
        panel->setPosition({22.f, 76.f});
        m_mainLayer->addChild(panel);

        auto panelAccent = CCLayerColor::create({70, 174, 255, 255});
        panelAccent->setContentSize({3.f, 82.f});
        panelAccent->setPosition({22.f, 76.f});
        m_mainLayer->addChild(panelAccent);

        m_statusArea = SimpleTextArea::create("Ready. Checking backend connection...", "chatFont.fnt", 0.58f, 338.f);
        m_statusArea->setWrappingMode(WrappingMode::WORD_WRAP);
        m_statusArea->setAlignment(kCCTextAlignmentLeft);
        m_statusArea->setMaxLines(5);
        m_statusArea->setAnchorPoint({0.f, 1.f});
        m_statusArea->setPosition({32.f, 152.f});
        m_mainLayer->addChild(m_statusArea);

        auto actionMenu = CCMenu::create();
        actionMenu->setPosition({0.f, 0.f});
        m_mainLayer->addChild(actionMenu);

        const char* labels[] = {"Overview", "Analyze", "Export", "Screenshot"};
        const float positions[] = {58.f, 153.f, 248.f, 343.f};
        for (int i = 0; i < 4; ++i) {
            auto sprite = ButtonSprite::create(labels[i]);
            if (!sprite) continue;
            sprite->setScale(i == 3 ? 0.43f : 0.49f);
            auto item = CCMenuItemSpriteExtra::create(sprite, this, menu_selector(DSFGDLWorkspace::onAction));
            item->setTag(i);
            item->setPosition({positions[i], 45.f});
            actionMenu->addChild(item);
        }

        auto style = Mod::get()->getSettingValue<std::string>("default-style");
        auto budget = Mod::get()->getSettingValue<int64_t>("object-budget");
        auto footerLabel = CCLabelBMFont::create(
            fmt::format("STYLE: {}  |  BUDGET: {}", style, budget).c_str(),
            "bigFont.fnt"
        );
        footerLabel->setScale(0.26f);
        footerLabel->setPosition({200.f, 18.f});
        m_mainLayer->addChild(footerLabel);

        this->pingBackend(true);
        return true;
    }

    void setStatus(std::string const& text, ccColor3B color = {235, 240, 255}) {
        if (!m_statusArea) return;
        m_statusArea->setColor(color);
        m_statusArea->setText(text);
    }

    void setConnectionStatus(bool online, std::string const& label) {
        m_backendOnline = online;
        if (!m_connectionLabel) return;
        m_connectionLabel->setString(label.c_str());
        m_connectionLabel->setColor(online ? ccColor3B{110, 235, 150} : ccColor3B{255, 130, 130});
    }

    int64_t requestTimeoutSeconds() const {
        auto val = Mod::get()->getSettingValue<int64_t>("request-timeout");
        return std::clamp<int64_t>(val, 5, 300);
    }

    Result<std::pair<std::string, std::string>> extractLiveLevel() {
        auto* lel = m_editorUI ? m_editorUI->m_editorLayer : nullptr;
        if (!lel) {
            return Err("Editor layer is unavailable.");
        }
        std::string name = (lel->m_level && !lel->m_level->m_levelName.empty())
            ? std::string(lel->m_level->m_levelName)
            : std::string("Untitled");

        std::string k4 = lel->getLevelString();
        if (k4.empty() && lel->m_level) {
            k4 = lel->m_level->m_levelString;
        }
        if (trimCopy(k4).empty()) {
            return Err("Current level has no level data yet. Add objects in the editor first.");
        }
        return Ok(std::make_pair(std::move(name), std::move(k4)));
    }

    void updateSectionHeader() {
        if (!m_sectionLabel) return;
        if (m_sections.empty()) {
            m_sectionLabel->setString("Section: Not analyzed");
            return;
        }
        if (m_currentSection >= m_sections.size()) {
            m_currentSection = 0;
        }
        auto const& sec = m_sections[m_currentSection];
        auto left = sec["bounds"]["left"].asInt().unwrapOr(0);
        auto right = sec["bounds"]["right"].asInt().unwrapOr(0);
        bool hasPlan = m_sectionPlans.contains(m_currentSection);
        m_sectionLabel->setString(
            fmt::format(
                "Section {}/{} [{}..{}]{}",
                m_currentSection + 1,
                m_sections.size(),
                left,
                right,
                hasPlan ? " *" : ""
            ).c_str()
        );
    }

    void showCurrentSectionSummary() {
        if (m_sections.empty()) return;
        auto const& sec = m_sections[m_currentSection];
        auto summary = sec["gameplay_summary"].asString().unwrapOr("No summary.");
        if (m_sectionPlans.contains(m_currentSection)) {
            auto const& plan = m_sectionPlans[m_currentSection];
            size_t count = 0;
            if (auto arr = plan["objects"].asArray()) {
                count = arr.unwrap().size();
            }
            this->setStatus(
                fmt::format("{} | Designed: {} deco objects.", summary, count),
                {160, 240, 185}
            );
        } else {
            this->setStatus(summary);
        }
    }

    void pingBackend(bool showInStatus) {
        auto urlRes = normalizeBackendUrl(Mod::get()->getSettingValue<std::string>("backend-url"));
        if (!urlRes) {
            this->setConnectionStatus(false, "Backend: Invalid URL");
            if (showInStatus) {
                this->setStatus(urlRes.unwrapErr(), {255, 140, 140});
            }
            return;
        }
        std::string baseUrl = urlRes.unwrap();
        m_healthTask.spawn(
            "DSFGDL Health Check",
            web::WebRequest{}
                .timeout(asp::Duration::fromSecs(std::min<int64_t>(10, this->requestTimeoutSeconds())))
                .get(baseUrl + "/health"),
            [this, baseUrl, showInStatus](web::WebResponse res) {
                auto parsed = parseBackendResult(res, baseUrl);
                if (!parsed) {
                    this->setConnectionStatus(false, "Backend: Offline");
                    if (showInStatus) {
                        this->setStatus(parsed.unwrapErr(), {255, 150, 150});
                    }
                    return;
                }
                auto const& resVal = parsed.unwrap();
                auto ver = resVal["version"].asString().unwrapOr("ok");
                bool keyReady = true;
                if (resVal.contains("diagnostics") && resVal["diagnostics"].isObject()) {
                    keyReady = resVal["diagnostics"]["api_key_configured"].asBool().unwrapOr(true);
                }
                this->setConnectionStatus(
                    true,
                    keyReady
                        ? fmt::format("Backend: Connected ({})", ver)
                        : fmt::format("Backend: Connected ({}, no API key)", ver)
                );
                if (showInStatus) {
                    if (!keyReady) {
                        this->setStatus(
                            fmt::format(
                                "Connected to {}, but DSFGDL_API_KEY is not set on the backend. Analyze/Export work; set DSFGDL_API_KEY to run AI Design.",
                                baseUrl
                            ),
                            {255, 220, 130}
                        );
                    } else {
                        this->setStatus(
                            fmt::format(
                                "Connected to {}. Click Analyze to split the level into sections, then enter Ask AI instructions and click Design.",
                                baseUrl
                            ),
                            {175, 245, 195}
                        );
                    }
                }
            }
        );
    }

    void runAnalyze(bool chainDesignAfter) {
        if (m_isBusy) {
            this->setStatus("A backend request is already running. Please wait.", {255, 220, 130});
            return;
        }
        auto urlRes = normalizeBackendUrl(Mod::get()->getSettingValue<std::string>("backend-url"));
        if (!urlRes) {
            this->setStatus(urlRes.unwrapErr(), {255, 140, 140});
            return;
        }
        auto lvlRes = this->extractLiveLevel();
        if (!lvlRes) {
            this->setStatus(lvlRes.unwrapErr(), {255, 175, 120});
            return;
        }
        std::string baseUrl = urlRes.unwrap();
        auto [levelName, k4] = lvlRes.unwrap();

        auto body = matjson::makeObject({
            { "k4_string", k4 },
            { "level_name", levelName },
            { "section_width", 900 }
        });

        m_isBusy = true;
        this->setStatus(fmt::format("Analyzing '{}' on {}...", levelName, baseUrl), {150, 210, 255});

        m_actionTask.spawn(
            "DSFGDL Analyze Level",
            web::WebRequest{}
                .timeout(asp::Duration::fromSecs(this->requestTimeoutSeconds()))
                .bodyJSON(body)
                .post(baseUrl + "/api/level/analyze"),
            [this, baseUrl, chainDesignAfter](web::WebResponse res) {
                m_isBusy = false;
                auto parsed = parseBackendResult(res, baseUrl);
                if (!parsed) {
                    this->setConnectionStatus(false, "Backend: Error");
                    this->setStatus(parsed.unwrapErr(), {255, 140, 140});
                    return;
                }
                this->setConnectionStatus(true, "Backend: Connected");
                auto const& result = parsed.unwrap();
                m_levelName = result["name"].asString().unwrapOr("Untitled");
                m_levelObjectCount = result["object_count"].asInt().unwrapOr(0);

                m_sections.clear();
                m_sectionPlans.clear();
                m_sectionSerializedObjects.clear();
                m_currentSection = 0;
                if (auto arr = result["sections"].asArray()) {
                    m_sections = arr.unwrap();
                }

                m_usedGroups.clear();
                if (auto gArr = result["used_groups"].asArray()) {
                    for (auto const& v : gArr.unwrap()) {
                        if (auto g = v.asInt()) m_usedGroups.push_back(static_cast<int>(g.unwrap()));
                    }
                }
                m_usedColorChannels.clear();
                if (auto cArr = result["used_color_channels"].asArray()) {
                    for (auto const& v : cArr.unwrap()) {
                        if (auto c = v.asInt()) m_usedColorChannels.push_back(static_cast<int>(c.unwrap()));
                    }
                }

                this->updateSectionHeader();
                if (m_sections.empty()) {
                    this->setStatus("Analysis returned no sections.", {255, 190, 120});
                    return;
                }

                if (chainDesignAfter) {
                    this->runDesignCurrentSection();
                } else {
                    auto const& sec = m_sections[m_currentSection];
                    this->setStatus(
                        fmt::format(
                            "Analyzed '{}' ({} objects, {} sections). {}",
                            m_levelName,
                            m_levelObjectCount,
                            m_sections.size(),
                            sec["gameplay_summary"].asString().unwrapOr("")
                        ),
                        {175, 245, 195}
                    );
                    this->tryRestoreSession(baseUrl);
                }
            }
        );
    }

    static void mergeUniqueInt(std::vector<int>& vec, int val) {
        if (val <= 0) return;
        if (std::find(vec.begin(), vec.end(), val) == vec.end()) {
            vec.push_back(val);
        }
    }

    void mergeSerializedIds(matjson::Value const& serialized) {
        if (!serialized.isObject()) return;
        if (serialized.contains("master_group")) {
            if (auto g = serialized["master_group"].asInt()) {
                mergeUniqueInt(m_usedGroups, static_cast<int>(g.unwrap()));
            }
        }
        if (serialized.contains("named_groups") && serialized["named_groups"].isObject()) {
            for (auto const& [_, v] : serialized["named_groups"]) {
                if (auto g = v.asInt()) {
                    mergeUniqueInt(m_usedGroups, static_cast<int>(g.unwrap()));
                }
            }
        }
        if (serialized.contains("allocated_color_channels")) {
            if (auto arr = serialized["allocated_color_channels"].asArray()) {
                for (auto const& v : arr.unwrap()) {
                    if (auto c = v.asInt()) {
                        mergeUniqueInt(m_usedColorChannels, static_cast<int>(c.unwrap()));
                    }
                }
            }
        }
    }

    void runDesignCurrentSection() {
        if (m_isBusy) {
            this->setStatus("A backend request is already running. Please wait.", {255, 220, 130});
            return;
        }
        if (m_sections.empty()) {
            this->runAnalyze(true);
            return;
        }
        auto urlRes = normalizeBackendUrl(Mod::get()->getSettingValue<std::string>("backend-url"));
        if (!urlRes) {
            this->setStatus(urlRes.unwrapErr(), {255, 140, 140});
            return;
        }
        std::string baseUrl = urlRes.unwrap();
        auto style = Mod::get()->getSettingValue<std::string>("default-style");
        if (style.empty()) style = "Modern Glow";
        auto budget = std::clamp<int64_t>(
            Mod::get()->getSettingValue<int64_t>("object-budget"), 25, 3000
        );
        std::string instructions = m_askInput ? trimCopy(m_askInput->getString()) : "";
        if (instructions.empty()) {
            instructions = "Decorate this section cleanly while keeping all gameplay clear and readable.";
        }

        std::vector<matjson::Value> groupsArr;
        groupsArr.reserve(m_usedGroups.size());
        for (int g : m_usedGroups) groupsArr.push_back(g);

        std::vector<matjson::Value> colorsArr;
        colorsArr.reserve(m_usedColorChannels.size());
        for (int c : m_usedColorChannels) colorsArr.push_back(c);

        auto body = matjson::makeObject({
            { "section", m_sections[m_currentSection] },
            { "style_mix", matjson::makeObject({{ style, 100 }}) },
            { "instructions", instructions },
            { "object_budget", static_cast<int>(budget) },
            { "detail", "medium" },
            { "density", "medium" },
            { "used_groups", groupsArr },
            { "used_color_channels", colorsArr },
            { "force_ldm", false }
        });

        size_t targetSection = m_currentSection;
        m_isBusy = true;
        this->setStatus(
            fmt::format("AI Designer generating section {}/{} ({})...", targetSection + 1, m_sections.size(), style),
            {150, 210, 255}
        );

        m_actionTask.spawn(
            "DSFGDL Design Section",
            web::WebRequest{}
                .timeout(asp::Duration::fromSecs(this->requestTimeoutSeconds()))
                .bodyJSON(body)
                .post(baseUrl + "/api/level/decorate-section"),
            [this, baseUrl, targetSection](web::WebResponse res) {
                m_isBusy = false;
                auto parsed = parseBackendResult(res, baseUrl);
                if (!parsed) {
                    this->setStatus(parsed.unwrapErr(), {255, 140, 140});
                    return;
                }
                auto const& result = parsed.unwrap();
                if (!result.contains("plan")) {
                    this->setStatus("Backend response missing decoration plan.", {255, 140, 140});
                    return;
                }
                auto const& plan = result["plan"];
                m_sectionPlans[targetSection] = plan;
                if (result.contains("serialized")) {
                    this->mergeSerializedIds(result["serialized"]);
                    std::vector<std::string> serializedObjects;
                    if (auto objects = result["serialized"]["gd_objects"].asArray()) {
                        for (auto const& value : objects.unwrap()) {
                            if (auto raw = value.asString()) serializedObjects.push_back(raw.unwrap());
                        }
                    }
                    m_sectionSerializedObjects[targetSection] = std::move(serializedObjects);
                }
                this->updateSectionHeader();
                this->saveSessionSnapshot(baseUrl);

                size_t objCount = 0;
                if (auto arr = plan["objects"].asArray()) {
                    objCount = arr.unwrap().size();
                }
                auto notes = plan["notes"].asString().unwrapOr("Decoration generated.");
                this->setStatus(
                    fmt::format("Section {} designed ({} GD objects, checkpoint saved). {} Click Export to save copy.",
                        targetSection + 1, objCount, notes),
                    {175, 245, 195}
                );
            }
        );
    }

    void tryRestoreSession(std::string const& baseUrl) {
        auto payload = matjson::makeObject({
            { "session_id", sanitizeFilename(m_levelName) }
        });
        m_sessionTask.spawn(
            "DSFGDL Restore Session",
            web::WebRequest{}
                .timeout(asp::Duration::fromSecs(10))
                .bodyJSON(payload)
                .post(baseUrl + "/api/sessions/load"),
            [this](web::WebResponse res) {
                if (!res.ok()) return;
                auto jsonRes = res.json();
                if (!jsonRes) return;
                auto const& root = jsonRes.unwrap();
                if (!root["ok"].asBool().unwrapOr(false) || !root.contains("result")) return;
                auto const& sess = root["result"];
                if (!sess.contains("sections") || !sess["sections"].isObject()) return;

                size_t restoredCount = 0;
                for (size_t i = 0; i < m_sections.size(); ++i) {
                    auto key = fmt::format("section-{:02d}", i + 1);
                    if (sess["sections"].contains(key) && sess["sections"][key].isObject()) {
                        m_sectionPlans[i] = sess["sections"][key];
                        ++restoredCount;
                    }
                }
                if (sess.contains("used_groups")) {
                    if (auto gArr = sess["used_groups"].asArray()) {
                        for (auto const& v : gArr.unwrap()) {
                            if (auto g = v.asInt()) mergeUniqueInt(m_usedGroups, static_cast<int>(g.unwrap()));
                        }
                    }
                }
                if (sess.contains("used_color_channels")) {
                    if (auto cArr = sess["used_color_channels"].asArray()) {
                        for (auto const& v : cArr.unwrap()) {
                            if (auto c = v.asInt()) mergeUniqueInt(m_usedColorChannels, static_cast<int>(c.unwrap()));
                        }
                    }
                }
                if (restoredCount > 0) {
                    this->updateSectionHeader();
                    this->setStatus(
                        fmt::format(
                            "Analyzed '{}' ({} objects, {} sections). Restored {} decorated section(s) from checkpoint.",
                            m_levelName,
                            m_levelObjectCount,
                            m_sections.size(),
                            restoredCount
                        ),
                        {175, 245, 195}
                    );
                }
            }
        );
    }

    void saveSessionSnapshot(std::string const& baseUrl) {
        matjson::Value secObj = matjson::Value::object();
        for (auto const& [idx, plan] : m_sectionPlans) {
            secObj[fmt::format("section-{:02d}", idx + 1)] = plan;
        }
        auto style = Mod::get()->getSettingValue<std::string>("default-style");
        if (style.empty()) style = "Modern Glow";

        std::vector<matjson::Value> groupsArr;
        groupsArr.reserve(m_usedGroups.size());
        for (int g : m_usedGroups) groupsArr.push_back(g);

        std::vector<matjson::Value> colorsArr;
        colorsArr.reserve(m_usedColorChannels.size());
        for (int c : m_usedColorChannels) colorsArr.push_back(c);

        auto payload = matjson::makeObject({
            { "session_id", sanitizeFilename(m_levelName) },
            { "level_name", m_levelName },
            { "source_format", "gmd" },
            { "style_mix", matjson::makeObject({{ style, 100 }}) },
            { "current_section", static_cast<int>(m_currentSection) },
            { "used_groups", groupsArr },
            { "used_color_channels", colorsArr },
            { "sections", secObj }
        });
        m_sessionTask.spawn(
            "DSFGDL Save Session",
            web::WebRequest{}
                .timeout(asp::Duration::fromSecs(15))
                .bodyJSON(payload)
                .post(baseUrl + "/api/sessions/save"),
            [](web::WebResponse res) {
                if (!res.ok()) {
                    log::warn("DSFGDL: session snapshot save failed (HTTP {})", res.code());
                }
            }
        );
    }

    void captureEditorScreenshot() {
        auto* editorLayer = m_editorUI ? m_editorUI->m_editorLayer : nullptr;
        if (!editorLayer) {
            this->setStatus("Cannot capture screenshot: editor layer is unavailable.", {255, 140, 140});
            return;
        }
        // Screenshot Test is available before AI Design. If this section has no
        // generated objects, use a tiny set of ordinary GD blocks as temporary
        // render probes. They are never saved into the level.
        bool testMode = m_sections.empty() || !m_sectionPlans.contains(m_currentSection);
        std::string objectStream;
        if (testMode) {
            // Standard serialized GD block objects at the beginning of the level.
            // This lets users verify object instantiation, rendering, capture and
            // the Continue/Deny review flow without depending on the AI backend.
            objectStream = "1,1,2,30,3,30;1,1,2,60,3,30;1,1,2,90,3,30;1,1,2,120,3,30";
        } else {
            auto serializedIt = m_sectionSerializedObjects.find(m_currentSection);
            if (serializedIt == m_sectionSerializedObjects.end() || serializedIt->second.empty()) {
                this->setStatus("This section has no serialized GD objects yet. Run Ask AI / Send again to generate them.", {255, 200, 120});
                return;
            }
            for (auto const& object : serializedIt->second) {
                if (!objectStream.empty()) objectStream.push_back(';');
                objectStream += object;
            }
        }

        // These objects exist only long enough to render the screenshot and are
        // removed immediately after capture (or on every handled failure path).
        auto created = editorLayer->createObjectsFromString(objectStream, true, true);
        if (!created || created->count() == 0) {
            this->setStatus("Geometry Dash could not instantiate the generated decoration objects.", {255, 140, 140});
            return;
        }

        // Apply preview colors directly to the temporary sprites so the screenshot
        // does not depend on newly allocated color channels being committed to the level.
        if (!testMode) {
        auto const& plan = m_sectionPlans[m_currentSection];
        if (auto planObjects = plan["objects"].asArray()) {
            auto count = std::min<int>(created->count(), static_cast<int>(planObjects.unwrap().size()));
            for (int i = 0; i < count; ++i) {
                auto* object = static_cast<GameObject*>(created->objectAtIndex(i));
                auto const& spec = planObjects.unwrap()[i];
                auto color = spec["color"].asString().unwrapOr("#FFFFFF");
                if (color.size() == 7 && color[0] == '#') {
                    auto hex = [](char ch) -> int {
                        if (ch >= '0' && ch <= '9') return ch - '0';
                        if (ch >= 'a' && ch <= 'f') return ch - 'a' + 10;
                        if (ch >= 'A' && ch <= 'F') return ch - 'A' + 10;
                        return 15;
                    };
                    ccColor3B rgb{
                        static_cast<GLubyte>(hex(color[1]) * 16 + hex(color[2])),
                        static_cast<GLubyte>(hex(color[3]) * 16 + hex(color[4])),
                        static_cast<GLubyte>(hex(color[5]) * 16 + hex(color[6]))
                    };
                    object->setObjectColor(rgb);
                }
                auto opacity = spec["opacity"].asDouble().unwrapOr(1.0);
                object->setOpacity(static_cast<GLubyte>(std::clamp(opacity, 0.0, 1.0) * 255.0));
            }
        }
        }

        auto winSize = CCDirector::sharedDirector()->getWinSize();
        auto width = std::max(1, static_cast<int>(winSize.width));
        auto height = std::max(1, static_cast<int>(winSize.height));
        auto renderTexture = CCRenderTexture::create(width, height);
        if (!renderTexture) {
            for (int i = created->count() - 1; i >= 0; --i) {
                editorLayer->removeObject(static_cast<GameObject*>(created->objectAtIndex(i)), true);
            }
            this->setStatus("Could not create the screenshot render target.", {255, 140, 140});
            return;
        }

        // Capture the editor scene without DSFGDL's own overlay. Visiting the
        // running scene while this workspace popup is visible captures the popup
        // over the editor and can produce a large blank/white panel in the preview.
        // Keep the full-scene visit (needed for the editor's other scene children),
        // but temporarily hide DSFGDL UI and restore its visibility immediately.
        auto* editorMenu = m_editorUI->getChildByID("dsfgdl-editor-menu"_spr);
        bool workspaceWasVisible = this->isVisible();
        bool editorMenuWasVisible = editorMenu && editorMenu->isVisible();

        this->setVisible(false);
        if (editorMenu) editorMenu->setVisible(false);

        renderTexture->beginWithClear(0.f, 0.f, 0.f, 1.f);
        auto runningScene = CCDirector::sharedDirector()->getRunningScene();
        if (runningScene) {
            runningScene->visit();
        } else {
            editorLayer->visit();
        }
        renderTexture->end();

        if (editorMenu) editorMenu->setVisible(editorMenuWasVisible);
        this->setVisible(workspaceWasVisible);

        auto image = renderTexture->newCCImage(true);
        auto saveDir = Mod::get()->getSaveDir();
        auto directoryResult = file::createDirectoryAll(saveDir);
        auto screenshotPath = saveDir / "editor-preview.png";
        bool saved = image && directoryResult && image->saveToFile(screenshotPath.string().c_str(), true);
        CC_SAFE_DELETE(image);

        // Always remove the temporary objects; the user's original level stays unchanged.
        for (int i = created->count() - 1; i >= 0; --i) {
            editorLayer->removeObject(static_cast<GameObject*>(created->objectAtIndex(i)), true);
        }

        if (!saved) {
            this->setStatus("Temporary objects were removed, but the editor screenshot could not be saved.", {255, 140, 140});
            return;
        }

        auto pathText = screenshotPath.string();
        auto popup = ScreenshotReviewPopup::create(pathText, [this, pathText, testMode](bool approved) {
            if (approved) {
                this->setStatus(
                    fmt::format("{} screenshot approved (temporary GD objects removed). Saved: {}", testMode ? "Test" : "AI preview", pathText),
                    {175, 245, 195}
                );
            } else {
                this->setStatus("Screenshot denied. Temporary objects were already removed; the original level is unchanged.", {255, 200, 130});
            }
        });
        if (!popup) {
            this->setStatus(fmt::format("Screenshot saved to {}, but the preview popup could not be opened.", pathText), {255, 200, 130});
            return;
        }
        if (testMode) {
            this->setStatus("Screenshot Test captured temporary GD blocks without AI Design. Review with Continue or Deny.", {175, 220, 255});
        }
        popup->show();
    }

    void runExport() {
        if (m_isBusy) {
            this->setStatus("A backend request is already running. Please wait.", {255, 220, 130});
            return;
        }
        if (m_sectionPlans.empty()) {
            this->setStatus("No AI decoration generated yet. Click Design first.", {255, 200, 120});
            return;
        }
        auto urlRes = normalizeBackendUrl(Mod::get()->getSettingValue<std::string>("backend-url"));
        if (!urlRes) {
            this->setStatus(urlRes.unwrapErr(), {255, 140, 140});
            return;
        }
        auto lvlRes = this->extractLiveLevel();
        if (!lvlRes) {
            this->setStatus(lvlRes.unwrapErr(), {255, 175, 120});
            return;
        }
        std::string baseUrl = urlRes.unwrap();
        auto [levelName, k4] = lvlRes.unwrap();

        std::vector<matjson::Value> plansArr;
        plansArr.reserve(m_sectionPlans.size());
        for (auto const& [_, plan] : m_sectionPlans) {
            plansArr.push_back(plan);
        }

        auto body = matjson::makeObject({
            { "k4_string", k4 },
            { "level_name", levelName },
            { "plans", plansArr },
            { "output_format", "gmd" }
        });

        m_isBusy = true;
        this->setStatus("Exporting separate decorated .gmd copy...", {150, 210, 255});

        m_actionTask.spawn(
            "DSFGDL Export Level",
            web::WebRequest{}
                .timeout(asp::Duration::fromSecs(this->requestTimeoutSeconds()))
                .bodyJSON(body)
                .post(baseUrl + "/api/level/export"),
            [this, baseUrl, levelName](web::WebResponse res) {
                m_isBusy = false;
                auto parsed = parseBackendResult(res, baseUrl);
                if (!parsed) {
                    this->setStatus(parsed.unwrapErr(), {255, 140, 140});
                    return;
                }
                auto const& result = parsed.unwrap();
                auto b64 = result["level_base64"].asString();
                if (!b64) {
                    this->setStatus("Backend export response missing level_base64.", {255, 140, 140});
                    return;
                }
                auto bytesRes = decodeBase64(b64.unwrap());
                if (!bytesRes) {
                    this->setStatus(bytesRes.unwrapErr(), {255, 140, 140});
                    return;
                }

                auto saveDir = Mod::get()->getSaveDir();
                (void)file::createDirectoryAll(saveDir);
                auto filename = fmt::format("{}_DSFGDL.gmd", sanitizeFilename(levelName));
                auto targetPath = saveDir / filename;
                auto writeRes = file::writeBinarySafe(targetPath, bytesRes.unwrap());
                if (!writeRes) {
                    this->setStatus(
                        fmt::format("Failed to write exported file: {}", writeRes.unwrapErr()),
                        {255, 140, 140}
                    );
                    return;
                }

                auto added = result["stats"]["added_object_count"].asInt().unwrapOr(0);
                auto total = result["stats"]["total_object_count"].asInt().unwrapOr(0);
                this->saveSessionSnapshot(baseUrl);
                this->setStatus(
                    fmt::format(
                        "Exported separate copy (+{} deco, {} total) to {}",
                        added,
                        total,
                        targetPath.string()
                    ),
                    {175, 245, 195}
                );
            }
        );
    }

    void onPrevSection(CCObject*) {
        if (m_sections.empty()) return;
        m_currentSection = (m_currentSection == 0) ? (m_sections.size() - 1) : (m_currentSection - 1);
        this->updateSectionHeader();
        this->showCurrentSectionSummary();
    }

    void onNextSection(CCObject*) {
        if (m_sections.empty()) return;
        m_currentSection = (m_currentSection + 1) % m_sections.size();
        this->updateSectionHeader();
        this->showCurrentSectionSummary();
    }

    void onSendAskAI(CCObject*) {
        this->runDesignCurrentSection();
    }

    void onAction(CCObject* sender) {
        auto item = static_cast<CCMenuItem*>(sender);
        switch (item->getTag()) {
            case 0:
                this->pingBackend(true);
                break;
            case 1:
                this->runAnalyze(false);
                break;
            case 2:
                this->runExport();
                break;
            case 3:
                this->captureEditorScreenshot();
                break;
        }
    }

public:
    static DSFGDLWorkspace* create(EditorUI* editorUI) {
        auto ret = new DSFGDLWorkspace();
        if (ret->init(editorUI)) {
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
        if (auto popup = DSFGDLWorkspace::create(this)) {
            popup->show();
        }
    }
};
