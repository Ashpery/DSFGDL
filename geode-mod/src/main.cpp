#include <Geode/Geode.hpp>
#include <Geode/modify/EditorUI.hpp>
#include <Geode/ui/Popup.hpp>
#include <Geode/ui/GeodeUI.hpp>
#include <Geode/utils/async.hpp>
#include <Geode/utils/web.hpp>

#include <algorithm>
#include <cctype>
#include <cstdint>
#include <chrono>
#include <fstream>
#include <functional>
#include <iterator>
#include <fstream>
#include <iterator>
#include <map>
#include <memory>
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

web::WebRequest makeBackendRequest() {
    web::WebRequest request;
    auto token = Mod::get()->getSettingValue<std::string>("backend-access-token");
    if (!token.empty()) {
        request.header("Authorization", "Bearer " + token);
    }
    return request;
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

std::string encodeBase64(std::string_view input) {
    static constexpr char alphabet[] =
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    std::string out;
    out.reserve(((input.size() + 2) / 3) * 4);
    for (size_t i = 0; i < input.size(); i += 3) {
        const auto a = static_cast<uint8_t>(input[i]);
        const auto b = i + 1 < input.size() ? static_cast<uint8_t>(input[i + 1]) : 0;
        const auto c = i + 2 < input.size() ? static_cast<uint8_t>(input[i + 2]) : 0;
        const uint32_t value = (static_cast<uint32_t>(a) << 16)
            | (static_cast<uint32_t>(b) << 8)
            | static_cast<uint32_t>(c);
        out.push_back(alphabet[(value >> 18) & 0x3F]);
        out.push_back(alphabet[(value >> 12) & 0x3F]);
        out.push_back(i + 1 < input.size() ? alphabet[(value >> 6) & 0x3F] : '=');
        out.push_back(i + 2 < input.size() ? alphabet[value & 0x3F] : '=');
    }
    return out;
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
    bool m_decided = false;

    bool init(std::string const& imagePath, std::function<void(bool)> decision) {
        if (!Popup::init(400.f, 280.f)) return false;
        m_decision = std::move(decision);
        this->setTitle("Screenshot Preview", "goldFont.fnt", 0.65f, 18.f);

        auto image = CCSprite::create(imagePath.c_str());
        if (!image) return false;
        auto imageSize = image->getContentSize();
        if (imageSize.width <= 0.f || imageSize.height <= 0.f) return false;
        const float scale = std::min(340.f / imageSize.width, 185.f / imageSize.height);
        image->setScale(scale);
        image->setPosition({200.f, 164.f});
        m_mainLayer->addChild(image);

        auto hint = CCLabelBMFont::create("Only Continue sends this screenshot to the backend.", "chatFont.fnt");
        hint->setScale(0.34f);
        hint->setPosition({200.f, 68.f});
        m_mainLayer->addChild(hint);

        auto menu = CCMenu::create();
        menu->setPosition({0.f, 0.f});
        m_mainLayer->addChild(menu);

        auto continueSprite = ButtonSprite::create("Continue");
        auto denySprite = ButtonSprite::create("Deny");
        if (continueSprite) {
            continueSprite->setScale(0.65f);
            auto item = CCMenuItemSpriteExtra::create(
                continueSprite, this, menu_selector(ScreenshotReviewPopup::onContinue)
            );
            item->setPosition({135.f, 35.f});
            menu->addChild(item);
        }
        if (denySprite) {
            denySprite->setScale(0.65f);
            auto item = CCMenuItemSpriteExtra::create(
                denySprite, this, menu_selector(ScreenshotReviewPopup::onDeny)
            );
            item->setPosition({265.f, 35.f});
            menu->addChild(item);
        }
        return true;
    }

    void decide(bool approved) {
        if (m_decided) return;
        m_decided = true;
        if (m_decision) m_decision(approved);
        this->removeFromParentAndCleanup(true);
    }

    void onContinue(CCObject*) { this->decide(true); }
    void onDeny(CCObject*) { this->decide(false); }

    void onClose(CCObject* sender) override {
        if (!m_decided) {
            m_decided = true;
            if (m_decision) m_decision(false);
        }
        Popup::onClose(sender);
    }

public:
    static ScreenshotReviewPopup* create(
        std::string const& imagePath,
        std::function<void(bool)> decision
    ) {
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
    inline static DSFGDLWorkspace* s_instance = nullptr;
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
    std::vector<matjson::Value> m_chatHistory;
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

        m_askInput = TextInput::create(356.f, "Ask AI: describe decoration for this section...", "chatFont.fnt");
        m_askInput->setPosition({200.f, 174.f});
        m_askInput->setMaxCharCount(400);
        m_mainLayer->addChild(m_askInput);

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

        const char* labels[] = {"Overview", "Analyze", "Ask AI", "Screenshot", "Design", "Critic", "Cycle", "Export"};
        const float positions[] = {25.f, 75.f, 125.f, 175.f, 225.f, 275.f, 325.f, 375.f};
        for (int i = 0; i < 8; ++i) {
            auto sprite = ButtonSprite::create(labels[i]);
            if (!sprite) continue;
            sprite->setScale(0.31f);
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
        footerLabel->setPosition({170.f, 18.f});
        m_mainLayer->addChild(footerLabel);

        auto settingsMenu = CCMenu::create();
        settingsMenu->setPosition({0.f, 0.f});
        m_mainLayer->addChild(settingsMenu);

        auto settingsSprite = ButtonSprite::create("Settings");
        if (settingsSprite) {
            settingsSprite->setScale(0.48f);
            auto settingsButton = CCMenuItemSpriteExtra::create(
                settingsSprite, this, menu_selector(DSFGDLWorkspace::onSettings)
            );
            settingsButton->setPosition({350.f, 18.f});
            settingsMenu->addChild(settingsButton);
        }

        this->pingBackend(true);
        return true;
    }

    void setStatus(std::string const& text, ccColor3B color = {235, 240, 255}) {
        if (!m_statusArea) return;
        m_statusArea->setColor(ccColor4B{color.r, color.g, color.b, 255});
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
            makeBackendRequest()
                .timeout(std::chrono::seconds(std::min<int64_t>(10, this->requestTimeoutSeconds())))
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
            makeBackendRequest()
                .timeout(std::chrono::seconds(this->requestTimeoutSeconds()))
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
            makeBackendRequest()
                .timeout(std::chrono::seconds(this->requestTimeoutSeconds()))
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

    void runAskDesigner() {
        if (m_isBusy) {
            this->setStatus("A backend request is already running. Please wait.", {255, 220, 130});
            return;
        }
        std::string message = m_askInput ? trimCopy(m_askInput->getString()) : "";
        if (message.empty()) {
            this->setStatus("Type a question for AI Designer in the input field first.", {255, 200, 120});
            return;
        }
        auto urlRes = normalizeBackendUrl(Mod::get()->getSettingValue<std::string>("backend-url"));
        if (!urlRes) {
            this->setStatus(urlRes.unwrapErr(), {255, 140, 140});
            return;
        }
        std::string baseUrl = urlRes.unwrap();
        std::vector<matjson::Value> history = m_chatHistory;
        auto body = matjson::makeObject({
            { "message", message },
            { "history", history }
        });
        m_isBusy = true;
        this->setStatus("AI Designer is thinking...", {150, 210, 255});
        m_actionTask.spawn(
            "DSFGDL Ask Designer",
            makeBackendRequest()
                .timeout(std::chrono::seconds(this->requestTimeoutSeconds()))
                .bodyJSON(body)
                .post(baseUrl + "/api/designer/chat"),
            [this, message](web::WebResponse res) {
                m_isBusy = false;
                auto parsed = parseBackendResult(res, "Designer chat");
                if (!parsed) {
                    this->setStatus(parsed.unwrapErr(), {255, 140, 140});
                    return;
                }
                auto reply = parsed.unwrap()["reply"].asString().unwrapOr("");
                if (reply.empty()) {
                    this->setStatus("Designer returned an empty reply.", {255, 140, 140});
                    return;
                }
                m_chatHistory.push_back(matjson::makeObject({
                    { "role", "user" }, { "content", message }
                }));
                m_chatHistory.push_back(matjson::makeObject({
                    { "role", "assistant" }, { "content", reply }
                }));
                while (m_chatHistory.size() > 12) m_chatHistory.erase(m_chatHistory.begin());
                this->setStatus("Designer: " + reply, {190, 220, 255});
            }
        );
    }

    void sendScreenshotToDesigner(std::string baseUrl, std::string png) {
        auto body = matjson::makeObject({
            { "screenshot_base64", encodeBase64(png) },
            { "image_mime", "image/png" }
        });

        this->setStatus("Screenshot approved. Sending it to AI Designer...", {150, 210, 255});
        m_actionTask.spawn(
            "DSFGDL Send Screenshot to Designer",
            makeBackendRequest()
                .timeout(std::chrono::seconds(this->requestTimeoutSeconds()))
                .bodyJSON(body)
                .post(baseUrl + "/api/designer/inspect-screenshot"),
            [this, baseUrl](web::WebResponse res) {
                m_isBusy = false;
                auto parsed = parseBackendResult(res, baseUrl);
                if (!parsed) {
                    this->setStatus(parsed.unwrapErr(), {255, 140, 140});
                    return;
                }

                auto const& result = parsed.unwrap();
                std::string report = "Designer screenshot review:\n";
                auto summary = result["summary"].asString().unwrapOr("Screenshot inspected.");
                report += summary;

                if (auto issues = result["issues"].asArray()) {
                    int shown = 0;
                    for (auto const& issue : issues.unwrap()) {
                        if (shown++ >= 2) break;
                        auto severity = issue["severity"].asString().unwrapOr("suggestion");
                        auto area = issue["area"].asString().unwrapOr("Visible area");
                        auto problem = issue["problem"].asString().unwrapOr("");
                        auto fix = issue["suggested_fix"].asString().unwrapOr("");
                        if (!problem.empty()) {
                            report += fmt::format("\n{} — {}: {}", severity, area, problem);
                        }
                        if (!fix.empty()) report += "\nSuggested fix: " + fix;
                    }
                    if (issues.unwrap().empty()) report += "\nNo clear decoration issues found.";
                }

                if (auto strengths = result["strengths"].asArray()) {
                    if (!strengths.unwrap().empty()) {
                        auto strength = strengths.unwrap().front().asString().unwrapOr("");
                        if (!strength.empty()) report += "\nStrength: " + strength;
                    }
                }
                this->setStatus(report, {190, 220, 255});
            }
        );
    }

    void runSendScreenshot() {
        if (m_isBusy) {
            this->setStatus("A backend request is already running. Please wait.", {255, 220, 130});
            return;
        }
        auto urlRes = normalizeBackendUrl(Mod::get()->getSettingValue<std::string>("backend-url"));
        if (!urlRes) {
            this->setStatus(urlRes.unwrapErr(), {255, 140, 140});
            return;
        }

        auto* director = CCDirector::sharedDirector();
        auto* scene = director ? director->getRunningScene() : nullptr;
        if (!scene || !m_editorUI) {
            this->setStatus("Cannot capture the editor screenshot: editor scene is unavailable.", {255, 140, 140});
            return;
        }

        auto winSize = director->getWinSize();
        if (winSize.width <= 0 || winSize.height <= 0) {
            this->setStatus("Cannot capture the editor screenshot: invalid screen size.", {255, 140, 140});
            return;
        }
        auto* capture = CCRenderTexture::create(
            static_cast<int>(winSize.width),
            static_cast<int>(winSize.height)
        );
        if (!capture) {
            this->setStatus("Could not create the screenshot render target.", {255, 140, 140});
            return;
        }

        m_isBusy = true;
        this->setStatus("Capturing screenshot. Review it before sending it to AI Designer...", {150, 210, 255});

        // Hide DSFGDL itself so the captured image contains the editor, not this popup.
        this->setVisible(false);
        capture->begin();
        scene->visit();
        capture->end();
        this->setVisible(true);

        const std::string screenshotName = "dsfgdl-send.png";
        if (!capture->saveToFile(screenshotName.c_str(), kCCImageFormatPNG)) {
            m_isBusy = false;
            this->setStatus("Screenshot capture failed while saving the PNG.", {255, 140, 140});
            return;
        }

        const std::string writablePath = CCFileUtils::sharedFileUtils()->getWritablePath().c_str();
        const std::string screenshotPath = writablePath + screenshotName;
        std::ifstream screenshotFile(screenshotPath, std::ios::binary);
        if (!screenshotFile) {
            m_isBusy = false;
            this->setStatus("Screenshot was saved but could not be read from the game folder.", {255, 140, 140});
            return;
        }
        const std::istreambuf_iterator<char> pngBegin(screenshotFile);
        const std::istreambuf_iterator<char> pngEnd{};
        std::string png(pngBegin, pngEnd);
        if (png.empty() || png.size() > 8 * 1024 * 1024) {
            m_isBusy = false;
            this->setStatus(
                png.empty() ? "Captured screenshot is empty." : "Captured screenshot exceeds the 8 MB limit.",
                {255, 140, 140}
            );
            return;
        }

        const std::string baseUrl = urlRes.unwrap();
        auto screenshotPayload = std::make_shared<std::string>(std::move(png));
        auto preview = ScreenshotReviewPopup::create(
            screenshotPath,
            [this, baseUrl, screenshotPayload](bool approved) mutable {
                if (!approved) {
                    m_isBusy = false;
                    this->setStatus("Screenshot denied. Nothing was sent to the backend.", {255, 200, 130});
                    return;
                }
                this->sendScreenshotToDesigner(baseUrl, std::move(*screenshotPayload));
            }
        );
        if (!preview) {
            m_isBusy = false;
            this->setStatus("Screenshot was captured, but its preview could not be opened. Nothing was sent.", {255, 140, 140});
            return;
        }

        this->setStatus("Review the screenshot. Continue sends it to AI Designer; Deny cancels.", {175, 220, 255});
        preview->show();
    }

    void runCriticCurrentSection() {
        if (m_isBusy) {
            this->setStatus("A backend request is already running. Please wait.", {255, 220, 130});
            return;
        }
        auto it = m_sectionPlans.find(m_currentSection);
        if (it == m_sectionPlans.end()) {
            this->setStatus("Designer has not created a plan for this section yet. Click Design first.", {255, 200, 120});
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
        auto body = matjson::makeObject({
            { "section", m_sections.empty() ? matjson::Value::object() : m_sections[m_currentSection] },
            { "style_mix", matjson::makeObject({{ style, 100 }}) },
            { "decoration_plan", it->second }
        });
        m_isBusy = true;
        this->setStatus("AI Critic reviewing the current Designer plan...", {190, 180, 255});
        m_actionTask.spawn(
            "DSFGDL Critic Review",
            makeBackendRequest()
                .timeout(std::chrono::seconds(this->requestTimeoutSeconds()))
                .bodyJSON(body)
                .post(baseUrl + "/api/critic/plan"),
            [this, baseUrl](web::WebResponse res) {
                m_isBusy = false;
                auto parsed = parseBackendResult(res, baseUrl);
                if (!parsed) {
                    this->setStatus(parsed.unwrapErr(), {255, 140, 140});
                    return;
                }
                auto const& result = parsed.unwrap();
                bool approved = result["approved"].asBool().unwrapOr(false);
                int score = static_cast<int>(result["score"].asInt().unwrapOr(0));
                std::string report = fmt::format(
                    "AI Critic: {}/100 — {}.",
                    score, approved ? "APPROVED" : "REVISION NEEDED"
                );
                if (auto issues = result["issues"].asArray()) {
                    int count = 0;
                    for (auto const& issue : issues.unwrap()) {
                        if (count++ >= 3) break;
                        auto value = issue.asString().unwrapOr("");
                        if (!value.empty()) report += "\n• " + value;
                    }
                }
                if (auto fixes = result["revision_instructions"].asArray()) {
                    int count = 0;
                    for (auto const& fix : fixes.unwrap()) {
                        if (count++ >= 2) break;
                        auto value = fix.asString().unwrapOr("");
                        if (!value.empty()) report += "\nDesigner feedback: " + value;
                    }
                }
                this->setStatus(report, approved ? ccColor3B{175, 245, 195} : ccColor3B{255, 205, 130});
            }
        );
    }

    void runDesignerCriticCycle() {
        if (m_isBusy) {
            this->setStatus("A backend request is already running. Please wait.", {255, 220, 130});
            return;
        }
        if (m_sections.empty()) {
            this->setStatus("Analyze the level before starting the Designer-Critic cycle.", {255, 200, 120});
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
        auto body = matjson::makeObject({
            { "section", m_sections[m_currentSection] },
            { "style_mix", matjson::makeObject({{ style, 100 }}) },
            { "instructions", instructions },
            { "object_budget", static_cast<int>(budget) },
            { "detail", "medium" },
            { "density", "medium" },
            { "used_groups", matjson::Value::array() },
            { "used_color_channels", matjson::Value::array() },
            { "force_ldm", false }
        });
        size_t targetSection = m_currentSection;
        m_isBusy = true;
        this->setStatus("Designer is creating. Critic will review and request a revision if needed...", {150, 210, 255});
        m_actionTask.spawn(
            "DSFGDL Designer Critic Cycle",
            makeBackendRequest()
                .timeout(std::chrono::seconds(this->requestTimeoutSeconds()))
                .bodyJSON(body)
                .post(baseUrl + "/api/design/critic-cycle"),
            [this, baseUrl, targetSection](web::WebResponse res) {
                m_isBusy = false;
                auto parsed = parseBackendResult(res, baseUrl);
                if (!parsed) {
                    this->setStatus(parsed.unwrapErr(), {255, 140, 140});
                    return;
                }
                auto const& result = parsed.unwrap();
                if (!result.contains("plan") || !result["plan"].isObject()) {
                    this->setStatus("Designer-Critic response is missing the decoration plan.", {255, 140, 140});
                    return;
                }
                m_sectionPlans[targetSection] = result["plan"];
                this->updateSectionHeader();
                this->saveSessionSnapshot(baseUrl);

                std::string transcript;
                if (auto lines = result["dialogue"].asArray()) {
                    for (auto const& line : lines.unwrap()) {
                        auto speaker = line["speaker"].asString().unwrapOr("AI");
                        auto message = line["message"].asString().unwrapOr("");
                        if (message.empty()) continue;
                        if (!transcript.empty()) transcript += "\n";
                        transcript += speaker + ": " + message;
                    }
                }
                auto score = result["critique"]["score"].asInt().unwrapOr(0);
                bool approved = result["critique"]["approved"].asBool().unwrapOr(false);
                if (transcript.empty()) {
                    transcript = "Designer and Critic completed the review cycle.";
                }
                transcript += fmt::format("\nFinal Critic score: {}/100 — {}. Click Export to save the separate copy.",
                    score, approved ? "approved" : "not approved");
                this->setStatus(transcript, approved ? ccColor3B{175, 245, 195} : ccColor3B{255, 205, 130});
            }
        );
    }

    void tryRestoreSession(std::string const& baseUrl) {
        auto payload = matjson::makeObject({
            { "session_id", sanitizeFilename(m_levelName) }
        });
        m_sessionTask.spawn(
            "DSFGDL Restore Session",
            makeBackendRequest()
                .timeout(std::chrono::seconds(10))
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
            makeBackendRequest()
                .timeout(std::chrono::seconds(15))
                .bodyJSON(payload)
                .post(baseUrl + "/api/sessions/save"),
            [](web::WebResponse res) {
                if (!res.ok()) {
                    log::warn("DSFGDL: session snapshot save failed (HTTP {})", res.code());
                }
            }
        );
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
            makeBackendRequest()
                .timeout(std::chrono::seconds(this->requestTimeoutSeconds()))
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

    void onSettings(CCObject*) {
        geode::openSettingsPopup(Mod::get());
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
                this->runAskDesigner();
                break;
            case 3:
                this->runSendScreenshot();
                break;
            case 4:
                this->runDesignCurrentSection();
                break;
            case 5:
                this->runCriticCurrentSection();
                break;
            case 6:
                this->runDesignerCriticCycle();
                break;
            case 7:
                this->runExport();
                break;
        }
    }

public:
    void onExit() override {
        if (s_instance == this) s_instance = nullptr;
        Popup::onExit();
    }

    void onClose(CCObject* sender) override {
        // Keep the popup and its TaskHolders alive while an action is running.
        if (m_isBusy) {
            this->setStatus("Request continues in the background. Reopen DSFGDL to see the result.", {150, 210, 255});
            this->setVisible(false);
            return;
        }
        if (s_instance == this) s_instance = nullptr;
        Popup::onClose(sender);
    }

    static DSFGDLWorkspace* open(EditorUI* editorUI) {
        if (s_instance && s_instance->m_editorUI == editorUI) {
            s_instance->setVisible(true);
            return s_instance;
        }
        auto ret = create(editorUI);
        if (ret) {
            s_instance = ret;
            ret->show();
        }
        return ret;
    }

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
        DSFGDLWorkspace::open(this);
    }
};
