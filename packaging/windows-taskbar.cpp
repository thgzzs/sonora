// Native thumbnail toolbar. Calls run on the Qt window's owning thread.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <shobjidl.h>

#include <array>
#include <cstdint>
#include <cwchar>
#include <new>

namespace {
constexpr size_t icon_size = 24;
constexpr UINT previous_id = 0x5351;
constexpr UINT toggle_id = 0x5352;
constexpr UINT next_id = 0x5353;

bool glyph(int index, int x, int y) {
    if (y < 5 || y > 18) return false;
    if (index == 2) return (x >= 6 && x <= 9) || (x >= 14 && x <= 17);
    if (index == 0) x = 23 - x;
    if (index != 1 && x >= 17 && x <= 19) return true;
    const int center_distance = y < 12 ? 11 - y : y - 12;
    return x >= 5 && x <= 16 - 2 * center_distance;
}

HICON make_icon(int index) {
    BITMAPINFO info{};
    info.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
    info.bmiHeader.biWidth = icon_size;
    info.bmiHeader.biHeight = -static_cast<LONG>(icon_size);
    info.bmiHeader.biPlanes = 1;
    info.bmiHeader.biBitCount = 32;
    info.bmiHeader.biCompression = BI_RGB;
    void* bits = nullptr;
    HBITMAP color = CreateDIBSection(nullptr, &info, DIB_RGB_COLORS, &bits, nullptr, 0);
    if (!color) return nullptr;
    std::array<std::uint8_t, 4 * icon_size> blank{};
    HBITMAP mask = CreateBitmap(icon_size, icon_size, 1, 1, blank.data());
    if (!mask) {
        DeleteObject(color);
        return nullptr;
    }
    auto* pixel = static_cast<std::uint32_t*>(bits);
    for (int y = 0; y < icon_size; ++y) {
        for (int x = 0; x < icon_size; ++x) {
            const bool edge = glyph(index, x - 1, y) || glyph(index, x + 1, y)
                              || glyph(index, x, y - 1) || glyph(index, x, y + 1);
            *pixel++ = glyph(index, x, y) ? 0xfff5f6fa : edge ? 0xff171a20 : 0;
        }
    }
    ICONINFO icon{};
    icon.fIcon = TRUE;
    icon.hbmMask = mask;
    icon.hbmColor = color;
    HICON result = CreateIconIndirect(&icon);
    DeleteObject(mask);
    DeleteObject(color);
    return result;
}

struct ThumbnailToolbar {
    HWND window;
    ITaskbarList3* taskbar = nullptr;
    std::array<HICON, 4> icons{};
    bool initialized_com;
    bool added = false;

    ~ThumbnailToolbar() {
        if (taskbar) taskbar->Release();
        for (auto icon : icons) if (icon) DestroyIcon(icon);
        if (initialized_com) CoUninitialize();
    }
};
}

extern "C" __declspec(dllexport) void* stoctave_taskbar_open(HWND window) noexcept {
    const HRESULT init = CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED);
    if (FAILED(init) && init != RPC_E_CHANGED_MODE) return nullptr;
    auto* toolbar = new (std::nothrow) ThumbnailToolbar{window, nullptr, {}, SUCCEEDED(init)};
    if (!toolbar) {
        if (SUCCEEDED(init)) CoUninitialize();
        return nullptr;
    }
    if (FAILED(CoCreateInstance(CLSID_TaskbarList, nullptr, CLSCTX_INPROC_SERVER,
                                IID_PPV_ARGS(&toolbar->taskbar))) || FAILED(toolbar->taskbar->HrInit())) {
        delete toolbar;
        return nullptr;
    }
    for (int index = 0; index < 4; ++index) {
        toolbar->icons[index] = make_icon(index);
        if (!toolbar->icons[index]) {
            delete toolbar;
            return nullptr;
        }
    }
    return toolbar;
}

extern "C" __declspec(dllexport) void stoctave_taskbar_close(ThumbnailToolbar* toolbar) noexcept {
    delete toolbar;
}

extern "C" __declspec(dllexport) BOOL stoctave_taskbar_update(ThumbnailToolbar* toolbar, int playing,
        int previous, int playable, int next, const wchar_t* previous_label, const wchar_t* toggle_label,
        const wchar_t* next_label) noexcept {
    const std::array<UINT, 3> ids{previous_id, toggle_id, next_id};
    const std::array<HICON, 3> icons{toolbar->icons[0], toolbar->icons[playing ? 2 : 1], toolbar->icons[3]};
    const std::array<int, 3> enabled{previous, playable, next};
    const std::array<const wchar_t*, 3> labels{previous_label, toggle_label, next_label};
    std::array<THUMBBUTTON, 3> buttons{};
    for (size_t index = 0; index < buttons.size(); ++index) {
        auto& button = buttons[index];
        button.dwMask = THB_ICON | THB_TOOLTIP | THB_FLAGS;
        button.iId = ids[index];
        button.hIcon = icons[index];
        button.dwFlags = static_cast<THUMBBUTTONFLAGS>(THBF_DISMISSONCLICK | (enabled[index] ? THBF_ENABLED : THBF_DISABLED));
        wcsncpy_s(button.szTip, labels[index], _TRUNCATE);
    }
    const auto count = static_cast<UINT>(buttons.size());
    const auto result = toolbar->added ? toolbar->taskbar->ThumbBarUpdateButtons(toolbar->window, count, buttons.data())
                                       : toolbar->taskbar->ThumbBarAddButtons(toolbar->window, count, buttons.data());
    if (SUCCEEDED(result)) toolbar->added = true;
    return SUCCEEDED(result);
}
