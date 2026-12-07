"""Bound subprocess output and lifetime, including descendants on both platforms."""

import ctypes
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
from ctypes import wintypes


class ProcessLimitError(ValueError):
    pass


def windows_job(process, memory):
    class Basic(ctypes.Structure):
        _fields_ = [("per_process", ctypes.c_int64), ("per_job", ctypes.c_int64),
                    ("flags", wintypes.DWORD), ("minimum", ctypes.c_size_t),
                    ("maximum", ctypes.c_size_t), ("active", wintypes.DWORD),
                    ("affinity", ctypes.c_size_t), ("priority", wintypes.DWORD),
                    ("scheduling", wintypes.DWORD)]

    class IO(ctypes.Structure):
        _fields_ = [(name, ctypes.c_uint64) for name in ["ro", "wo", "oo", "rb", "wb", "ob"]]

    class Extended(ctypes.Structure):
        _fields_ = [("basic", Basic), ("io", IO), ("process_memory", ctypes.c_size_t),
                    ("job_memory", ctypes.c_size_t), ("peak_process", ctypes.c_size_t),
                    ("peak_job", ctypes.c_size_t)]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.CreateJobObjectW(None, None)
    if not handle:
        raise ProcessLimitError("Could not establish Windows process isolation.")
    limits = Extended()
    limits.basic.flags = 0x2000 | 0x200  # KILL_ON_JOB_CLOSE and JOB_MEMORY
    limits.job_memory = memory
    if not kernel.SetInformationJobObject(handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)) or not kernel.AssignProcessToJobObject(handle, wintypes.HANDLE(int(process._handle))):
        kernel.CloseHandle(handle)
        raise ProcessLimitError("Could not establish Windows process isolation.")
    return lambda: kernel.CloseHandle(handle)


def run_bounded(command, *, timeout=120, stdout_limit=32 * 1024 * 1024,
                stderr_limit=64 * 1024, memory=1024 * 1024 * 1024, worker_env=None):
    # Native parsers need the platform and toolchain environment, not service secrets.
    inherited = ("PATH", "LANG", "LC_ALL", "LC_CTYPE", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT")
    environment = {key: os.environ[key] for key in inherited if key in os.environ}
    environment.update(worker_env or {})
    with tempfile.TemporaryDirectory(prefix="invaria-worker-") as directory:
        environment.update(HOME=directory, USERPROFILE=directory, TMPDIR=directory, TEMP=directory, TMP=directory)
        return _run_bounded(command, timeout, stdout_limit, stderr_limit, memory, directory, environment)


def _run_bounded(command, timeout, stdout_limit, stderr_limit, memory, directory, environment):
    # The bootstrap cannot launch the requested command until the parent attaches
    # the Job Object. On Unix it establishes RLIMIT_AS before launching the child.
    bootstrap = (
        "import sys,subprocess; sys.stdin.buffer.read(1); "
        + ("" if os.name == "nt" else f"import resource; resource.setrlimit(resource.RLIMIT_AS,({memory},{memory})); ")
        + "p=subprocess.Popen(sys.argv[1:],stdin=subprocess.DEVNULL); sys.exit(p.wait())"
    )
    process = subprocess.Popen(
        [sys.executable, "-I", "-c", bootstrap, *map(str, command)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        cwd=directory, env=environment,
        start_new_session=os.name != "nt",
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )
    close_job = None
    buffers = [bytearray(), bytearray()]
    overflow = threading.Event()

    def drain(stream, index, limit):
        try:
            while chunk := stream.read(8192):
                remaining = max(0, limit - len(buffers[index]))
                buffers[index].extend(chunk[:remaining])
                if len(chunk) > remaining:
                    overflow.set()
                    return
        finally:
            stream.close()

    threads = []
    try:
        if os.name == "nt":
            close_job = windows_job(process, memory)
        for index, (stream, limit) in enumerate([(process.stdout, stdout_limit), (process.stderr, stderr_limit)]):
            thread = threading.Thread(target=drain, args=(stream, index, limit), daemon=True)
            thread.start()
            threads.append(thread)
        process.stdin.write(b"1")
        process.stdin.close()
        deadline = time.monotonic() + timeout
        while process.poll() is None:
            if overflow.wait(0.02):
                raise ProcessLimitError("Worker output exceeded its limit.")
            if time.monotonic() >= deadline:
                raise ProcessLimitError("Worker exceeded its time limit.")
        for thread in threads:
            thread.join(timeout=max(0.1, deadline - time.monotonic()))
        if overflow.is_set():
            raise ProcessLimitError("Worker output exceeded its limit.")
        if any(t.is_alive() for t in threads):
            raise ProcessLimitError("Worker descendants did not close output.")
        return subprocess.CompletedProcess(command, process.returncode,
                                           buffers[0].decode("utf-8", errors="replace"),
                                           buffers[1].decode("utf-8", errors="replace"))
    finally:
        if close_job:
            close_job()
        elif os.name != "nt":
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        elif process.poll() is None:
            process.kill()
        process.wait(timeout=5)
        if process.stdin and not process.stdin.closed:
            process.stdin.close()
        for thread in threads:
            thread.join(timeout=2)
        if not threads:
            process.stdout.close()
            process.stderr.close()
