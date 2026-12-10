#define UNICODE
#define _UNICODE
#include <windows.h>
#include <wchar.h>
#include <stdlib.h>

static int fail(const wchar_t *message) {
    MessageBoxW(NULL, message, L"Stoctave Player", MB_OK | MB_ICONERROR);
    return 1;
}

int WINAPI wWinMain(HINSTANCE instance, HINSTANCE previous, PWSTR arguments, int show) {
    (void)instance;
    (void)previous;
    (void)show;
    wchar_t root[4096];
    DWORD length = GetModuleFileNameW(NULL, root, ARRAYSIZE(root));
    if (!length || length >= ARRAYSIZE(root)) return fail(L"Stoctave Player could not locate its files.");
    wchar_t *slash = wcsrchr(root, L'\\');
    if (!slash) return fail(L"Stoctave Player could not locate its files.");
    *slash = L'\0';
    wchar_t bin[4200], target[4200], config[4200], path[32768];
    swprintf(bin, ARRAYSIZE(bin), L"%ls\\runtime\\bin", root);
    swprintf(target, ARRAYSIZE(target), L"%ls\\pythonw.exe", bin);
    swprintf(config, ARRAYSIZE(config), L"%ls\\runtime", root);
    SetEnvironmentVariableW(L"PYTHONHOME", config);
    SetEnvironmentVariableW(L"PYTHONNOUSERSITE", L"1");
    SetEnvironmentVariableW(L"PYTHONPATH", NULL);
    SetEnvironmentVariableW(L"QT_QPA_PLATFORM_PLUGIN_PATH", NULL);
    DWORD old_length = GetEnvironmentVariableW(L"PATH", path, ARRAYSIZE(path));
    if (!old_length || old_length >= ARRAYSIZE(path)) path[0] = L'\0';
    SetEnvironmentVariableW(L"PATH", bin);
    swprintf(config, ARRAYSIZE(config), L"%ls\\runtime\\share\\qt6\\plugins", root);
    SetEnvironmentVariableW(L"QT_PLUGIN_PATH", config);
    swprintf(config, ARRAYSIZE(config), L"%ls\\runtime\\lib\\girepository-1.0", root);
    SetEnvironmentVariableW(L"GI_TYPELIB_PATH", config);
    swprintf(config, ARRAYSIZE(config), L"%ls\\runtime\\lib\\gio\\modules", root);
    SetEnvironmentVariableW(L"GIO_EXTRA_MODULES", config);
    swprintf(config, ARRAYSIZE(config), L"%ls\\runtime\\etc\\sonora-ca.pem", root);
    SetEnvironmentVariableW(L"SSL_CERT_FILE", config);
    swprintf(config, ARRAYSIZE(config), L"%ls\\runtime\\lib\\gstreamer-1.0", root);
    SetEnvironmentVariableW(L"GST_PLUGIN_SYSTEM_PATH_1_0", config);
    SetEnvironmentVariableW(L"GST_PLUGIN_PATH_1_0", NULL);
    SetEnvironmentVariableW(L"GST_PLUGIN_SYSTEM_PATH", NULL);
    SetEnvironmentVariableW(L"GST_PLUGIN_PATH", NULL);
    swprintf(config, ARRAYSIZE(config), L"%ls\\runtime\\libexec\\gstreamer-1.0\\gst-plugin-scanner.exe", root);
    SetEnvironmentVariableW(L"GST_PLUGIN_SCANNER_1_0", config);
    SetEnvironmentVariableW(L"GST_PLUGIN_SCANNER", config);
    if (wcslen(bin) + wcslen(path) + 2 < ARRAYSIZE(path)) {
        wchar_t combined[32768];
        swprintf(combined, ARRAYSIZE(combined), L"%ls;%ls", bin, path);
        SetEnvironmentVariableW(L"PATH", combined);
    }

    size_t size = wcslen(target) + wcslen(arguments) + 24;
    wchar_t *command = malloc(size * sizeof(wchar_t));
    if (!command) return fail(L"Stoctave Player could not start.");
    swprintf(command, size, L"\"%ls\" -m sonora %ls", target, arguments);
    /* Keep the bundled interpreter and its helpers in an unnamed, per-launch job. */
    HANDLE job = CreateJobObjectW(NULL, NULL);
    JOBOBJECT_EXTENDED_LIMIT_INFORMATION limits = {0};
    limits.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE | JOB_OBJECT_LIMIT_BREAKAWAY_OK;
    if (!job || !SetInformationJobObject(job, JobObjectExtendedLimitInformation, &limits, sizeof(limits))) {
        if (job) CloseHandle(job);
        free(command);
        return fail(L"Windows could not set up the player's process cleanup.");
    }
    SECURITY_ATTRIBUTES inherit = {sizeof(inherit), NULL, TRUE};
    HANDLE shutdown = CreateEventW(&inherit, TRUE, FALSE, NULL);
    if (!shutdown) {
        CloseHandle(job);
        free(command);
        return fail(L"Windows could not set up the player's shutdown event.");
    }
    wchar_t value[32];
    swprintf(value, ARRAYSIZE(value), L"%llu", (unsigned long long)(ULONG_PTR)shutdown);
    SetEnvironmentVariableW(L"SONORA_SHUTDOWN_HANDLE", value);
    swprintf(value, ARRAYSIZE(value), L"%lu", (unsigned long)GetCurrentProcessId());
    SetEnvironmentVariableW(L"SONORA_LAUNCHER_PID", value);
    SetEnvironmentVariableW(L"SONORA_PORTABLE_ROOT", root);
    STARTUPINFOW startup = {.cb = sizeof(startup)};
    PROCESS_INFORMATION process;
    BOOL launched = CreateProcessW(target, command, NULL, NULL, TRUE, CREATE_SUSPENDED, NULL, NULL, &startup, &process);
    free(command);
    if (!launched) {
        CloseHandle(shutdown);
        CloseHandle(job);
        return fail(L"Stoctave Player could not start. Extract the entire archive before opening Sonora.exe.");
    }
    if (!AssignProcessToJobObject(job, process.hProcess) || ResumeThread(process.hThread) == (DWORD)-1) {
        TerminateProcess(process.hProcess, 1);
        CloseHandle(process.hThread);
        CloseHandle(process.hProcess);
        CloseHandle(shutdown);
        CloseHandle(job);
        return fail(L"Windows could not start Stoctave Player in its process group.");
    }
    CloseHandle(process.hThread);
    HANDLE signals[] = {process.hProcess, shutdown};
    DWORD waited = WaitForMultipleObjects(ARRAYSIZE(signals), signals, FALSE, INFINITE);
    DWORD result = 1;
    if (waited == WAIT_OBJECT_0 ||
            (waited == WAIT_OBJECT_0 + 1 && WaitForSingleObject(process.hProcess, 12000) == WAIT_OBJECT_0)) {
        GetExitCodeProcess(process.hProcess, &result);
    } else {
        TerminateJobObject(job, 1);
        WaitForSingleObject(process.hProcess, 3000);
    }
    CloseHandle(shutdown);
    CloseHandle(job);
    CloseHandle(process.hProcess);
    return (int)result;
}
