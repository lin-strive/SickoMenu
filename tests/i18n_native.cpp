#include "i18n/Localization.h"
#include "imgui/imgui.h"
#include "imgui/imgui_internal.h"
#include "json.hpp"
#include <Windows.h>
#include <cassert>
#include <fstream>
#include <iostream>

HMODULE hModule;

int wmain(int argc, wchar_t** argv) {
    // Resource-only mapping. Never run the DLL entry point.
    hModule = LoadLibraryExW(argc > 1 ? argv[1] : L"x64\\Release\\SickoMenu.dll", nullptr,
        LOAD_LIBRARY_AS_DATAFILE | LOAD_LIBRARY_AS_IMAGE_RESOURCE);
    assert(hModule);
    nlohmann::json catalog;
    std::ifstream("locales/zh-CN.json") >> catalog;
    ImFontAtlas atlas;
    for (float size : {14.f, 21.f, 28.f}) {
        i18n::BuildFonts(atlas, size);
        std::cout << size << "px atlas " << atlas.TexWidth << "x" << atlas.TexHeight << std::endl;
        assert(i18n::Available());
        ImGui::CreateContext(&atlas);
        auto& io = ImGui::GetIO();
        io.IniFilename = nullptr;
        io.DisplaySize = ImVec2(1500, 1000);
        ImGuiID previous = 0;
        for (bool chinese : {false, true, false}) {
            i18n::Select(chinese);
            ImGui::NewFrame();
            ImGui::SetNextWindowSize(ImVec2(600, 400));
            ImGui::Begin("Localization test");
            auto label = i18n::Label("Language");
            auto id = ImGui::GetID(label);
            if (previous) {
                assert(previous == id);
                assert(ImGui::GetStateStorage()->GetInt(id) == 42);
            }
            ImGui::GetStateStorage()->SetInt(id, 42);
            previous = id;
            int language = chinese;
            ImGui::SetNextItemWidth(150 * size / 14);
            ImGui::Combo(label, &language, "English\0简体中文\0");
            assert(ImGui::GetItemRectMax().x <= ImGui::GetWindowPos().x + 500 * size / 14);
            for (const char* tab : {"About", "Settings", "Game", "Self", "Radar", "Replay",
                                    "Players", "Tasks", "Sabotage", "Doors", "Host", "Debug"})
                assert(ImGui::CalcTextSize(i18n::Label(tab), nullptr, true).x < 100 * size / 14);
            ImGui::End();
            ImGui::Render();
        }
        ImGui::DestroyContext();
        for (auto& [key, value] : catalog.items()) {
            i18n::Select(false);
            assert(key == i18n::Tr(key.c_str()));
            auto id = ImHashStr(i18n::Label(key.c_str()));
            i18n::Select(true);
            assert(id == ImHashStr(i18n::Label(key.c_str())));
            assert(value == i18n::Tr(key.c_str()));
            assert(!strcmp(i18n::Tr("__missing"), "__missing"));
        }
    }
    std::cout << catalog.size() << " entries passed" << std::endl;
    FreeLibrary(hModule);
}
