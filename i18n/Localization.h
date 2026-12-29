#pragma once

struct ImFontAtlas;
namespace i18n {
    void BuildFonts(ImFontAtlas& atlas, float size);
    bool Available();
    void Select(bool chinese);
    const char* Tr(const char* source);
    const char* Label(const char* source);
}
