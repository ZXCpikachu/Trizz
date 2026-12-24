// The runtime and entry script travel with this executable.
#ifdef _WIN32
#include <windows.h>
#include <wchar.h>

int WINAPI wWinMain(HINSTANCE instance, HINSTANCE previous, PWSTR args, int show) {
    static wchar_t root[32768], python[32768], command[32768];
    DWORD size = GetModuleFileNameW(NULL, root, 32768);
    if (!size || size >= 32768) return 1;
    *wcsrchr(root, L'\\') = 0;
    STARTUPINFOW startup = { .cb = sizeof(startup) };
    PROCESS_INFORMATION process;
    if (swprintf(python, 32768, L"%ls\\.local-ai\\rag\\venv\\Scripts\\pythonw.exe", root) < 0 ||
        swprintf(command, 32768, L"\"%ls\" -I -B -X utf8 \"%ls\\run.py\" %ls", python, root, args) < 0 ||
        !CreateProcessW(python, command, NULL, NULL, FALSE, 0, NULL, root, &startup, &process)) {
        MessageBoxW(NULL, L"Extract the complete TRIZ DSS folder before starting.",
                    L"TRIZ DSS", MB_ICONERROR);
        return 1;
    }
    CloseHandle(process.hThread);
    WaitForSingleObject(process.hProcess, INFINITE);
    DWORD code = 1;
    GetExitCodeProcess(process.hProcess, &code);
    CloseHandle(process.hProcess);
    return (int)code;
}
#else
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char **argv) {
    char root[PATH_MAX];
    ssize_t n = readlink("/proc/self/exe", root, sizeof(root));
    if (n <= 0 || n >= sizeof(root)) return 1;
    root[n] = 0;
    *strrchr(root, '/') = 0;
    if (chdir(root)) return 1;
    char *args[argc+6];
    args[0] = ".local-ai/rag/venv/bin/python";
    args[1] = "-I";
    args[2] = "-B";
    args[3] = "-X";
    args[4] = "utf8";
    args[5] = "run.py";
    for (int i = 1; i <= argc; i++) args[i+5] = argv[i];
    execv(args[0], args);
    perror("TRIZ DSS");
    return 1;
}
#endif
