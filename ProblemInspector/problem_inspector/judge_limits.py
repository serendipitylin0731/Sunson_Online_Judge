# -*- coding: utf-8 -*-
"""评测子进程入口和 Windows 内存限额。"""
import os
import sys

READY = b'\x01'
MEMORY_ERROR = 86
SETUP_ERROR = 87
MEMORY_MARKER = b'OJ: MemoryError'
SETUP_MARKER = b'OJ: memory limit setup failed'


def run_submission(limit):
    try:
        if os.name == 'nt':
            # 父进程先将解释器加入 Job，再允许加载环境及执行 main.py。
            if os.read(0, 1) != READY:
                raise RuntimeError('没有收到内存限额就绪信号')
        else:
            import resource
            _, hard = resource.getrlimit(resource.RLIMIT_AS)
            if hard != resource.RLIM_INFINITY:
                limit = min(limit, hard)
            resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
    except Exception as exc:
        sys.stderr.write('%s: %s\n' % (SETUP_MARKER.decode('ascii'), exc))
        sys.exit(SETUP_ERROR)

    try:
        import site

        # 恢复正常脚本的导入目录及第三方包，加载发生在限额生效之后。
        path = os.path.abspath('main.py')
        if sys.flags.isolated:
            sys.path.insert(0, os.path.dirname(path))
        else:
            sys.path[0] = os.path.dirname(path)
        sys.argv[:] = ['main.py']
        site.main()
        script = type(sys)('__main__')
        script.__file__ = path
        script.__cached__ = None
        script.__loader__ = type(__loader__)('__main__', path)
        sys.modules['__main__'] = script
        with open(path, 'rb') as source:
            code = compile(source.read(), path, 'exec')
        exec(code, script.__dict__)
    except MemoryError:
        os.write(2, b'\n' + MEMORY_MARKER + b'\n')
        sys.exit(MEMORY_ERROR)


if __name__ == '__main__':
    run_submission(int(sys.argv[1]))
elif os.name == 'nt':
    import ctypes
    from ctypes import wintypes

    class BasicLimits(ctypes.Structure):
        _fields_ = [
            ('PerProcessUserTimeLimit', ctypes.c_int64),
            ('PerJobUserTimeLimit', ctypes.c_int64),
            ('LimitFlags', wintypes.DWORD),
            ('MinimumWorkingSetSize', ctypes.c_size_t),
            ('MaximumWorkingSetSize', ctypes.c_size_t),
            ('ActiveProcessLimit', wintypes.DWORD),
            ('Affinity', ctypes.c_size_t),
            ('PriorityClass', wintypes.DWORD),
            ('SchedulingClass', wintypes.DWORD),
        ]

    class ExtendedLimits(ctypes.Structure):
        _fields_ = [
            ('BasicLimitInformation', BasicLimits),
            ('IoInfo', ctypes.c_uint64 * 6),
            ('ProcessMemoryLimit', ctypes.c_size_t),
            ('JobMemoryLimit', ctypes.c_size_t),
            ('PeakProcessMemoryUsed', ctypes.c_size_t),
            ('PeakJobMemoryUsed', ctypes.c_size_t),
        ]

    _kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    _kernel32.CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]
    _kernel32.CreateJobObjectW.restype = wintypes.HANDLE
    _kernel32.SetInformationJobObject.argtypes = [
        wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD,
    ]
    _kernel32.SetInformationJobObject.restype = wintypes.BOOL
    _kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _kernel32.OpenProcess.restype = wintypes.HANDLE
    _kernel32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    _kernel32.AssignProcessToJobObject.restype = wintypes.BOOL
    _kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    _kernel32.CloseHandle.restype = wintypes.BOOL

    _EXTENDED_LIMIT_INFORMATION = 9
    _JOB_MEMORY = 0x200
    _KILL_ON_JOB_CLOSE = 0x2000
    _PROCESS_SET_QUOTA = 0x100
    _PROCESS_TERMINATE = 0x1

    class WindowsMemoryJob:
        def __init__(self, limit):
            self.handle = _kernel32.CreateJobObjectW(None, None)
            if not self.handle:
                raise ctypes.WinError(ctypes.get_last_error())
            info = ExtendedLimits()
            info.BasicLimitInformation.LimitFlags = _JOB_MEMORY | _KILL_ON_JOB_CLOSE
            info.JobMemoryLimit = limit
            if not _kernel32.SetInformationJobObject(
                    self.handle, _EXTENDED_LIMIT_INFORMATION, ctypes.byref(info), ctypes.sizeof(info)):
                error = ctypes.WinError(ctypes.get_last_error())
                self.close()
                raise error

        def add_process(self, pid):
            process = _kernel32.OpenProcess(_PROCESS_SET_QUOTA | _PROCESS_TERMINATE, False, pid)
            if not process:
                raise ctypes.WinError(ctypes.get_last_error())
            try:
                if not _kernel32.AssignProcessToJobObject(self.handle, process):
                    raise ctypes.WinError(ctypes.get_last_error())
            finally:
                _kernel32.CloseHandle(process)

        def close(self):
            if self.handle:
                _kernel32.CloseHandle(self.handle)
                self.handle = None

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            self.close()
