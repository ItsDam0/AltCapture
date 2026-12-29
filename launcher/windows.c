/* Windows GUI launcher for AltCapture. No shell or console is launched. */
typedef unsigned int DWORD;
typedef int BOOL;
typedef void *HANDLE;
typedef __WCHAR_TYPE__ Wide;

typedef struct {
    DWORD cb;
    Wide *reserved, *desktop, *title;
    DWORD x, y, width, height, columns, lines, fill, flags;
    unsigned short show, bytes_reserved;
    unsigned char *reserved_bytes;
    HANDLE input, output, error;
} StartupInfo;
typedef struct { HANDLE process, thread; DWORD process_id, thread_id; } ProcessInfo;
_Static_assert(sizeof(StartupInfo) == 104, "STARTUPINFOW");
_Static_assert(sizeof(ProcessInfo) == 24, "PROCESS_INFORMATION");

extern DWORD (*GetModuleFileNameW)(HANDLE, Wide *, DWORD);
extern HANDLE (*CreateMutexW)(void *, BOOL, const Wide *);
extern DWORD (*GetLastError)(void);
extern BOOL (*CloseHandle)(HANDLE);
extern BOOL (*CreateProcessW)(const Wide *, Wide *, void *, void *, BOOL, DWORD, void *,
                              const Wide *, StartupInfo *, ProcessInfo *);
extern DWORD (*WaitForSingleObject)(HANDLE, DWORD);
extern BOOL (*GetExitCodeProcess)(HANDLE, DWORD *);
extern __attribute__((noreturn)) void (*ExitProcess)(DWORD);
extern int (*MessageBoxW)(HANDLE, const Wide *, const Wide *, unsigned);

enum { CAP = 4096 };
static Wide root[CAP], python[CAP], command[CAP * 2];
static StartupInfo startup;
static ProcessInfo child;

static DWORD measure(const Wide *text) {
    DWORD i = 0;
    while (text[i]) i++;
    return i;
}

static BOOL append(Wide *destination, DWORD capacity, const Wide *source) {
    DWORD end = measure(destination);
    DWORD n = measure(source);
    if (end + n >= capacity) return 0;
    for (DWORD i = 0; i <= n; i++) destination[end + i] = source[i];
    return 1;
}

static __attribute__((noreturn)) void fail(void) {
    MessageBoxW(0, L"Unable to start AltCapture.\r\nNo se pudo abrir AltCapture.\r\n"
                   L"Run the installer again. Ejecuta el instalador de nuevo.", L"AltCapture", 0x10);
    ExitProcess(1);
}

__attribute__((noreturn)) void entry(void) {
    HANDLE lock = CreateMutexW(0, 0, L"Local\\AltCapture.Desktop.06");
    if (!lock) fail();
    if (GetLastError() == 183) ExitProcess(0);
    DWORD count = GetModuleFileNameW(0, root, CAP);
    if (!count || count >= CAP) fail();
    while (count && root[count - 1] != L'\\') count--;
    if (!count) fail();
    root[count - 1] = 0;
    if (!append(python, CAP, root) || !append(python, CAP, L"\\runtime\\pythonw.exe")) fail();
    if (!append(command, CAP*2, L"\"") || !append(command, CAP*2, python) ||
        !append(command, CAP*2, L"\" -B \"") || !append(command, CAP*2, root) ||
        !append(command, CAP*2, L"\\app\\app.py\"")) fail();

    startup.cb = sizeof(startup);
    if (!CreateProcessW(python, command, 0, 0, 0, 0x08000000, 0, root, &startup, &child)) fail();
    CloseHandle(child.thread);
    DWORD result = 1;
    WaitForSingleObject(child.process, (DWORD)-1);
    GetExitCodeProcess(child.process, &result);
    CloseHandle(child.process);
    CloseHandle(lock);
    if (result) fail();
    ExitProcess(0);
}
