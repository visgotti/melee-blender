@echo off
setlocal EnableDelayedExpansion

REM Melee Extractor GUI Launcher for Windows
REM Compiles native UI on first run using embedded C source

set "SCRIPT_DIR=%~dp0"
set "BUILD_DIR=%SCRIPT_DIR%.build"
set "EXE_PATH=%BUILD_DIR%\MeleeExtractor.exe"

if exist "%EXE_PATH%" (
    start "" "%EXE_PATH%"
    exit /b 0
)

echo Building native Windows app (first run only)...
if not exist "%BUILD_DIR%" mkdir "%BUILD_DIR%"

REM Create embedded C source file
(
echo #define WIN32_LEAN_AND_MEAN
echo #define UNICODE
echo #define _UNICODE
echo #include ^<windows.h^>
echo #include ^<shellapi.h^>
echo #include ^<stdio.h^>
echo #define ID_CLEAR 1001
echo #define WM_LOG (WM_USER + 1^)
echo HWND g_hWnd, g_hLog, g_hStatus, g_hDrop;
echo HANDLE g_hProc;
echo WNDPROC g_OrigProc;
echo LRESULT CALLBACK WndProc(HWND, UINT, WPARAM, LPARAM^);
echo LRESULT CALLBACK DropProc(HWND, UINT, WPARAM, LPARAM^);
echo void StartExtract(const wchar_t*^);
echo DWORD WINAPI ReadThread(LPVOID^);
echo int WINAPI wWinMain(HINSTANCE hInst, HINSTANCE, LPWSTR, int nShow^) {
echo     OleInitialize(NULL^);
echo     WNDCLASSEXW wc = {sizeof(wc^), CS_HREDRAW^|CS_VREDRAW, WndProc, 0, 0, hInst, LoadIcon(NULL, IDI_APPLICATION^), LoadCursor(NULL, IDC_ARROW^), (HBRUSH^)(COLOR_WINDOW+1^), NULL, L"MeleeExt", NULL};
echo     RegisterClassExW(^&wc^);
echo     g_hWnd = CreateWindowExW(WS_EX_ACCEPTFILES, L"MeleeExt", L"Melee Extractor", WS_OVERLAPPEDWINDOW, CW_USEDEFAULT, CW_USEDEFAULT, 650, 550, NULL, NULL, hInst, NULL^);
echo     ShowWindow(g_hWnd, nShow^); UpdateWindow(g_hWnd^);
echo     MSG msg; while (GetMessage(^&msg, NULL, 0, 0^)^) { TranslateMessage(^&msg^); DispatchMessage(^&msg^); }
echo     OleUninitialize(^); return (int^)msg.wParam;
echo }
echo LRESULT CALLBACK WndProc(HWND hWnd, UINT msg, WPARAM wP, LPARAM lP^) {
echo     switch (msg^) {
echo     case WM_CREATE: {
echo         HINSTANCE hI = ((LPCREATESTRUCT^)lP^)-^>hInstance;
echo         HFONT hF = CreateFontW(14, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, L"Segoe UI"^);
echo         HFONT hM = CreateFontW(12, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, FIXED_PITCH, L"Consolas"^);
echo         g_hDrop = CreateWindowExW(WS_EX_ACCEPTFILES, L"STATIC", L"Drop Melee ISO Here", WS_CHILD^|WS_VISIBLE^|SS_CENTER, 20, 10, 590, 100, hWnd, NULL, hI, NULL^);
echo         SendMessage(g_hDrop, WM_SETFONT, (WPARAM^)hF, 1^); DragAcceptFiles(g_hDrop, TRUE^);
echo         g_OrigProc = (WNDPROC^)SetWindowLongPtr(g_hDrop, GWLP_WNDPROC, (LONG_PTR^)DropProc^);
echo         g_hStatus = CreateWindowExW(0, L"STATIC", L"Ready", WS_CHILD^|WS_VISIBLE, 20, 120, 590, 20, hWnd, NULL, hI, NULL^);
echo         SendMessage(g_hStatus, WM_SETFONT, (WPARAM^)hF, 1^);
echo         g_hLog = CreateWindowExW(WS_EX_CLIENTEDGE, L"EDIT", L"", WS_CHILD^|WS_VISIBLE^|WS_VSCROLL^|ES_MULTILINE^|ES_READONLY^|ES_AUTOVSCROLL, 20, 150, 590, 300, hWnd, NULL, hI, NULL^);
echo         SendMessage(g_hLog, WM_SETFONT, (WPARAM^)hM, 1^);
echo         HWND hB = CreateWindowExW(0, L"BUTTON", L"Clear", WS_CHILD^|WS_VISIBLE, 540, 460, 70, 30, hWnd, (HMENU^)ID_CLEAR, hI, NULL^);
echo         SendMessage(hB, WM_SETFONT, (WPARAM^)hF, 1^);
echo         return 0; }
echo     case WM_SIZE: { int w=LOWORD(lP^), h=HIWORD(lP^); SetWindowPos(g_hDrop, NULL, 20, 10, w-40, 100, SWP_NOZORDER^);
echo         SetWindowPos(g_hStatus, NULL, 20, 120, w-40, 20, SWP_NOZORDER^); SetWindowPos(g_hLog, NULL, 20, 150, w-40, h-210, SWP_NOZORDER^);
echo         SetWindowPos(GetDlgItem(hWnd, ID_CLEAR^), NULL, w-90, h-50, 70, 30, SWP_NOZORDER^); return 0; }
echo     case WM_COMMAND: if (LOWORD(wP^)==ID_CLEAR^) SetWindowTextW(g_hLog, L""^); return 0;
echo     case WM_DROPFILES: { HDROP hD=(HDROP^)wP; wchar_t f[MAX_PATH]; if (DragQueryFileW(hD, 0, f, MAX_PATH^)^) { wchar_t* e=wcsrchr(f, L'.'^^);
echo         if (e ^&^& _wcsicmp(e, L".iso"^)==0^) StartExtract(f^); } DragFinish(hD^); return 0; }
echo     case WM_LOG: { wchar_t* t=(wchar_t*^)lP; if (t^) { int n=GetWindowTextLength(g_hLog^); SendMessage(g_hLog, EM_SETSEL, n, n^);
echo         SendMessage(g_hLog, EM_REPLACESEL, 0, (LPARAM^)t^); free(t^); } return 0; }
echo     case WM_DESTROY: if (g_hProc^) { TerminateProcess(g_hProc, 0^); CloseHandle(g_hProc^); } PostQuitMessage(0^); return 0;
echo     } return DefWindowProc(hWnd, msg, wP, lP^); }
echo LRESULT CALLBACK DropProc(HWND hWnd, UINT msg, WPARAM wP, LPARAM lP^) {
echo     if (msg == WM_DROPFILES^) { SendMessage(GetParent(hWnd^), msg, wP, lP^); return 0; }
echo     return CallWindowProc(g_OrigProc, hWnd, msg, wP, lP^); }
echo typedef struct { HANDLE hPipe; } TD;
echo DWORD WINAPI ReadThread(LPVOID p^) { TD* d=(TD*^)p; char b[4096]; DWORD n;
echo     while (ReadFile(d-^>hPipe, b, 4095, ^&n, NULL^) ^&^& n^>0^) { b[n]=0; int w=MultiByteToWideChar(CP_UTF8, 0, b, -1, NULL, 0^);
echo         wchar_t* wb=(wchar_t*^)malloc(w*2^); if (wb^) { MultiByteToWideChar(CP_UTF8, 0, b, -1, wb, w^); PostMessage(g_hWnd, WM_LOG, 0, (LPARAM^)wb^); } }
echo     CloseHandle(d-^>hPipe^); free(d^); return 0; }
echo void StartExtract(const wchar_t* iso^) { wchar_t exe[MAX_PATH], py[MAX_PATH], sc[MAX_PATH], cmd[4096];
echo     GetModuleFileNameW(NULL, exe, MAX_PATH^); wchar_t* s=wcsrchr(exe, L'\\'^^); if (s^) *s=0;
echo     s=wcsrchr(exe, L'\\'^^); if (s^) *s=0;
echo     swprintf_s(py, MAX_PATH, L"%%s\\.venv\\Scripts\\python.exe", exe^);
echo     if (GetFileAttributesW(py^)==INVALID_FILE_ATTRIBUTES^) wcscpy_s(py, MAX_PATH, L"python"^);
echo     swprintf_s(sc, MAX_PATH, L"%%s\\cross-platform\\melee_exporter.py", exe^);
echo     if (GetFileAttributesW(sc^)==INVALID_FILE_ATTRIBUTES^) { SetWindowTextW(g_hStatus, L"Script not found"^); return; }
echo     if (g_hProc^) { TerminateProcess(g_hProc, 0^); CloseHandle(g_hProc^); g_hProc=NULL; }
echo     SetWindowTextW(g_hStatus, L"Extracting..."^);
echo     swprintf_s(cmd, 4096, L"\"%%s\" \"%%s\" \"%%s\" --no-blender", py, sc, iso^);
echo     HANDLE hR, hW; SECURITY_ATTRIBUTES sa={sizeof(sa^), NULL, TRUE};
echo     if (!CreatePipe(^&hR, ^&hW, ^&sa, 0^)^) { SetWindowTextW(g_hStatus, L"Pipe error"^); return; }
echo     SetHandleInformation(hR, HANDLE_FLAG_INHERIT, 0^);
echo     STARTUPINFOW si={sizeof(si^)}; si.dwFlags=STARTF_USESTDHANDLES^|STARTF_USESHOWWINDOW; si.hStdOutput=hW; si.hStdError=hW; si.wShowWindow=SW_HIDE;
echo     PROCESS_INFORMATION pi={0};
echo     if (!CreateProcessW(NULL, cmd, NULL, NULL, TRUE, CREATE_NO_WINDOW, NULL, exe, ^&si, ^&pi^)^) { CloseHandle(hR^); CloseHandle(hW^); SetWindowTextW(g_hStatus, L"Failed"^); return; }
echo     CloseHandle(hW^); g_hProc=pi.hProcess; CloseHandle(pi.hThread^);
echo     TD* td=(TD*^)malloc(sizeof(TD^)^); td-^>hPipe=hR; CreateThread(NULL, 0, ReadThread, td, 0, NULL^); }
) > "%BUILD_DIR%\main.c"

REM Try to find a C compiler
where cl >nul 2>&1
if %errorlevel% equ 0 (
    echo Using MSVC...
    cl /O2 /Fe:"%EXE_PATH%" "%BUILD_DIR%\main.c" user32.lib gdi32.lib shell32.lib ole32.lib /link /SUBSYSTEM:WINDOWS >nul 2>&1
    if exist "%EXE_PATH%" goto :launch
)

where gcc >nul 2>&1
if %errorlevel% equ 0 (
    echo Using GCC...
    gcc -O2 -o "%EXE_PATH%" "%BUILD_DIR%\main.c" -mwindows -luser32 -lgdi32 -lshell32 -lole32
    if exist "%EXE_PATH%" goto :launch
)

echo No C compiler found. Install Visual Studio Build Tools or MinGW.
echo Use extract.bat for CLI mode instead.
pause
exit /b 1

:launch
del "%BUILD_DIR%\main.c" 2>nul
del "%BUILD_DIR%\main.obj" 2>nul
echo Build complete!
start "" "%EXE_PATH%"
exit /b 0
