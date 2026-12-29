"""Sample the recorder and its workers during a capture."""
import os
import time
from pathlib import Path

if os.name == 'nt':
    import ctypes
    from ctypes import wintypes

    class MemoryCounters(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in (
                'PeakWorkingSetSize', 'WorkingSetSize', 'QuotaPeakPagedPoolUsage',
                'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage', 'QuotaNonPagedPoolUsage',
                'PagefileUsage', 'PeakPagefileUsage',
            )
        ]

    kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    psapi = ctypes.WinDLL('psapi', use_last_error=True)
    kernel32.OpenProcess.argtypes = wintypes.DWORD, wintypes.BOOL, wintypes.DWORD
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel32.GetProcessTimes.argtypes = (wintypes.HANDLE,) + (ctypes.POINTER(wintypes.FILETIME),) * 4
    psapi.GetProcessMemoryInfo.argtypes = (
        wintypes.HANDLE, ctypes.POINTER(MemoryCounters), wintypes.DWORD,
    )

    def process_sample(pid):
        handle = kernel32.OpenProcess(0x1010, False, pid)
        if not handle:
            return None
        counters = MemoryCounters(cb=ctypes.sizeof(MemoryCounters))
        created, exited, kernel, user = (wintypes.FILETIME() for _ in range(4))
        try:
            if (psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb)
                    and kernel32.GetProcessTimes(handle, ctypes.byref(created), ctypes.byref(exited),
                                                 ctypes.byref(kernel), ctypes.byref(user))):
                ticks = sum((item.dwHighDateTime << 32) + item.dwLowDateTime for item in (kernel, user))
                return ticks / 10_000_000, counters.WorkingSetSize
        finally:
            kernel32.CloseHandle(handle)

else:
    def process_sample(pid):
        try:
            fields = Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()
            cpu = (int(fields[11]) + int(fields[12])) / os.sysconf('SC_CLK_TCK')
            return cpu, int(fields[21]) * os.sysconf('SC_PAGE_SIZE')
        except (OSError, ValueError, IndexError):
            return None


class ResourceUsage:
    def __init__(self, *workers):
        self.pids = (os.getpid(), *(worker.pid for worker in workers if worker is not None))
        self.cores = os.cpu_count() or 1
        self.previous = {}
        self.last_sample = 0.0
        self.total_cpu = self.total_seconds = self.peak_cpu = 0.0
        self.peak_rss = self.samples = 0

    def sample(self):
        now = time.monotonic()
        elapsed = now - self.last_sample
        if elapsed < 1:
            return
        current = {pid: sample for pid in self.pids if (sample := process_sample(pid)) is not None}
        if not current:
            return
        self.samples += 1
        self.peak_rss = max(self.peak_rss, sum(memory for _, memory in current.values()))
        common = current.keys() & self.previous.keys()
        if common:
            used = sum(max(0, current[pid][0] - self.previous[pid][0]) for pid in common) / self.cores
            self.total_cpu += used
            self.total_seconds += elapsed
            self.peak_cpu = max(self.peak_cpu, 100 * used / elapsed)
        self.previous, self.last_sample = current, now

    def summary(self):
        if not self.samples:
            return ''
        result = f' | RAM (peak RSS): {self.peak_rss / 1048576:.1f} MiB'
        if self.total_seconds:
            result += (f' | CPU (avg/peak): {100 * self.total_cpu / self.total_seconds:.1f}%'
                       f' / {self.peak_cpu:.1f}%')
        return f'{result} | Samples: {self.samples}'
