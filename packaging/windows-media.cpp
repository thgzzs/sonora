// Small Windows SDK bridge. Qt receives native messages and owns the play queue.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <systemmediatransportcontrolsinterop.h>
#include <winrt/Windows.Foundation.h>
#include <winrt/Windows.Media.h>
#include <winrt/Windows.Storage.h>
#include <winrt/Windows.Storage.Streams.h>

#include <chrono>
#include <cstdint>
#include <memory>

using namespace winrt;
using namespace Windows::Media;
using namespace Windows::Storage;
using namespace Windows::Storage::Streams;

constexpr UINT media_message = WM_APP + 0x350;
enum Command { play = 1, pause, next, previous, stop, seek };

struct Session {
    SystemMediaTransportControls controls{nullptr};
    event_token buttons{};
    event_token positions{};

    ~Session() {
        if (!controls) return;
        try {
            if (buttons.value) controls.ButtonPressed(buttons);
            if (positions.value) controls.PlaybackPositionChangeRequested(positions);
            controls.PlaybackStatus(MediaPlaybackStatus::Closed);
            controls.IsEnabled(false);
        } catch (...) {}
    }
};

extern "C" __declspec(dllexport) void* sonora_media_open(HWND window) noexcept {
    try {
        init_apartment(apartment_type::multi_threaded);
    } catch (...) {
        return nullptr;
    }
    try {
        auto state = std::make_unique<Session>();
        auto interop = get_activation_factory<SystemMediaTransportControls>().as<ISystemMediaTransportControlsInterop>();
        check_hresult(interop->GetForWindow(window, guid_of<ISystemMediaTransportControls>(), put_abi(state->controls)));
        state->buttons = state->controls.ButtonPressed([window](auto const&, auto const& args) {
            Command command;
            switch (args.Button()) {
            case SystemMediaTransportControlsButton::Play: command = play; break;
            case SystemMediaTransportControlsButton::Pause: command = pause; break;
            case SystemMediaTransportControlsButton::Next: command = next; break;
            case SystemMediaTransportControlsButton::Previous: command = previous; break;
            case SystemMediaTransportControlsButton::Stop: command = stop; break;
            default: return;
            }
            PostMessageW(window, media_message, command, 0);
        });
        state->positions = state->controls.PlaybackPositionChangeRequested([window](auto const&, auto const& args) {
            auto position = std::chrono::duration_cast<std::chrono::milliseconds>(args.RequestedPlaybackPosition());
            PostMessageW(window, media_message, seek, static_cast<LPARAM>(position.count()));
        });
        return state.release();
    } catch (...) {
        uninit_apartment();
        return nullptr;
    }
}

extern "C" __declspec(dllexport) void sonora_media_close(Session* state) noexcept {
    delete state;
    uninit_apartment();
}

extern "C" __declspec(dllexport) void sonora_media_metadata(
        Session* state, const wchar_t* title, const wchar_t* artist, const wchar_t* album, const wchar_t* artwork) noexcept {
    try {
        auto updater = state->controls.DisplayUpdater();
        updater.ClearAll();
        if (*title) {
            updater.Type(MediaPlaybackType::Music);
            auto music = updater.MusicProperties();
            music.Title(title);
            music.Artist(artist);
            music.AlbumTitle(album);
            if (*artwork) {
                try {
                    updater.Thumbnail(RandomAccessStreamReference::CreateFromFile(StorageFile::GetFileFromPathAsync(artwork).get()));
                } catch (...) {}
            }
        }
        updater.Update();
    } catch (...) {}
}

extern "C" __declspec(dllexport) void sonora_media_state(Session* state, int status, int can_next,
        std::int64_t duration, std::int64_t position) noexcept {
    try {
        const bool active = status != 0;
        auto controls = state->controls;
        controls.IsEnabled(active);
        controls.IsPlayEnabled(active);
        controls.IsPauseEnabled(active);
        controls.IsStopEnabled(active);
        controls.IsPreviousEnabled(active);
        controls.IsNextEnabled(active && can_next);
        controls.PlaybackStatus(status == 2 ? MediaPlaybackStatus::Playing :
                                status == 1 ? MediaPlaybackStatus::Paused : MediaPlaybackStatus::Closed);
        if (active && duration > 0) {
            SystemMediaTransportControlsTimelineProperties timeline;
            timeline.StartTime({});
            timeline.MinSeekTime({});
            timeline.EndTime(std::chrono::milliseconds(duration));
            timeline.MaxSeekTime(std::chrono::milliseconds(duration));
            timeline.Position(std::chrono::milliseconds(position));
            controls.UpdateTimelineProperties(timeline);
        }
    } catch (...) {}
}
