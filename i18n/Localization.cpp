#include "Localization.h"
#include <Windows.h>
#include <filesystem>
#include <map>
#include <string>
#include "imgui/imgui.h"
#include "json.hpp"

extern HMODULE hModule;

namespace i18n {
    namespace {
        struct Entry {
            std::string text, englishLabel, chineseLabel;
        };
        using Table = std::map<std::string, Entry, std::less<>>;
        bool available = false;
        bool enabled = false;

        Table Load() {
            Table table;
            auto resource = FindResourceW(hModule, MAKEINTRESOURCEW(61001), MAKEINTRESOURCEW(10));
            if (!resource) return table;
            auto bytes = static_cast<const char*>(LockResource(LoadResource(hModule, resource)));
            if (!bytes) return table;
            auto dict = nlohmann::json::parse(bytes, bytes + SizeofResource(hModule, resource), nullptr, false);
            if (!dict.is_object()) return table;
            for (auto& [key, value] : dict.items()) {
                if (!value.is_string()) continue;
                auto text = value.get<std::string>();
                if (text.empty()) continue;
                auto suffix = key.find("###");
                auto id = suffix == std::string::npos ? "###" + key : key.substr(suffix);
                table.emplace(key, Entry{text, key.substr(0, key.find("##")) + id,
                    text.substr(0, text.find("##")) + id});
            }
            return table;
        }

        const Table& Dictionary() {
            static const Table table = Load();
            return table;
        }
    }

    bool Available() { return available; }
    void Select(bool chinese) { enabled = available && chinese; }

    const char* Tr(const char* source) {
        if (!enabled || !source) return source;
        auto it = Dictionary().find(source);
        return it == Dictionary().end() ? source : it->second.text.c_str();
    }

    const char* Label(const char* source) {
        if (!source) return source;
        auto it = Dictionary().find(source);
        if (it == Dictionary().end()) return source;
        return (enabled ? it->second.chineseLabel : it->second.englishLabel).c_str();
    }

    void BuildFonts(ImFontAtlas& atlas, float size) {
        available = enabled = false;
        atlas.Clear();
        wchar_t windows[MAX_PATH] = {};
        GetWindowsDirectoryW(windows, MAX_PATH);
        auto fonts = std::filesystem::path(windows) / L"Fonts";
        std::error_code ec;
        auto add = [&](const wchar_t* name, ImFontConfig* cfg, const ImWchar* ranges) {
            auto path = fonts / name;
            if (!std::filesystem::is_regular_file(path, ec)) return false;
            auto utf8 = path.u8string();
            return atlas.AddFontFromFileTTF(reinterpret_cast<const char*>(utf8.c_str()), size, cfg, ranges) != nullptr;
        };
        static const ImWchar original[] = { 0x20, 0xffff, 0 };
        if (!add(L"arial.ttf", nullptr, original)) atlas.AddFontDefault();
        ImFontGlyphRangesBuilder builder;
        builder.AddText("简体中文");
        for (auto& [key, entry] : Dictionary()) builder.AddText(entry.text.c_str());
        static ImVector<ImWchar> ranges; // Must outlive the atlas build.
        ranges.clear();
        builder.BuildRanges(&ranges);
        ImFontConfig cfg;
        cfg.MergeMode = true;
        cfg.OversampleH = cfg.OversampleV = 1;
        bool merged = add(L"msyh.ttc", &cfg, ranges.Data) || add(L"simsun.ttc", &cfg, ranges.Data);
        available = atlas.Build() && merged && !Dictionary().empty();
        if (available) {
            for (auto r = ranges.Data; *r; r += 2)
                for (int c = r[0]; c <= r[1]; ++c)
                    if (c >= 0x80 && !atlas.Fonts[0]->FindGlyphNoFallback((ImWchar)c))
                        available = false;
        }
    }
}
