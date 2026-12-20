#!/usr/bin/env python3
"""Supervise one explicitly started process group per Git worktree on POSIX.

The supervisor owns the child until stop, so the child's PID cannot be reused.
Programs must not detach from the process group. This is not a service manager.
"""
import fcntl
import hashlib
import os
import signal
import socket
import stat
import subprocess
import sys
import time
from pathlib import Path


def location():
    root = os.path.realpath(subprocess.check_output(['git', 'rev-parse', '--show-toplevel'], text=True).strip())
    name = hashlib.sha256(os.fsencode(root)).hexdigest()[:24]
    directory = Path('/tmp') / f'orca-worktree-{os.getuid()}-{name}'
    try:
        directory.mkdir(mode=0o700)
    except FileExistsError:
        pass
    info = directory.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700:
        raise RuntimeError('Unsafe worktree supervisor directory')
    return root, directory


def connect(path):
    client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    client.settimeout(8)
    try:
        client.connect(str(path))
    except BaseException:
        client.close()
        raise
    return client


def supervise(root, directory, command, lock):
    sockpath = directory / 'control.sock'
    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    child = None
    try:
        if sockpath.exists() or sockpath.is_symlink():
            raise RuntimeError('Stale control socket; manual inspection required')
        server.bind(str(sockpath))
        os.chmod(sockpath, 0o600)
        server.listen(1)
        child = subprocess.Popen(command, cwd=root, start_new_session=True)
        def terminate(_signum, _frame):
            raise KeyboardInterrupt
        signal.signal(signal.SIGTERM, terminate)
        while True:
            client, _ = server.accept()
            with client:
                request = client.recv(32)
                if request == b'ping':
                    client.sendall(b'ready')
                elif request == b'stop':
                    # Do not reap the leader before signaling the group: the PID
                    # remains reserved even when the leader has already exited.
                    for sig in (signal.SIGTERM, signal.SIGKILL):
                        try:
                            os.killpg(child.pid, sig)
                        except ProcessLookupError:
                            break
                        if sig == signal.SIGTERM:
                            time.sleep(1)
                    child.wait()
                    child = None
                    client.sendall(b'stopped')
                    break
    finally:
        if child is not None:
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            child.wait()
        server.close()
        try:
            sockpath.unlink()
        except FileNotFoundError:
            pass
        lock.close()


def main():
    if os.name != 'posix' or not hasattr(socket, 'AF_UNIX'):
        raise RuntimeError('POSIX Unix sockets and process groups are required')
    root, directory = location()
    path = directory / 'control.sock'
    if len(sys.argv) >= 3 and sys.argv[1] == 'start':
        lockpath = directory / 'lock'
        flags = os.O_CREAT | os.O_RDWR | getattr(os, 'O_NOFOLLOW', 0)
        lock = os.fdopen(os.open(lockpath, flags, 0o600), 'r+')
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError('A supervisor already exists for this worktree')
        if path.exists() or path.is_symlink():
            raise RuntimeError('Stale control socket; manual inspection required')
        # Transfer the lock to the child process. Do not daemonize the command
        # itself; descendants inherit its process group.
        pid = os.fork()
        if pid == 0:
            try:
                os.setsid()
                null = os.open(os.devnull, os.O_RDWR)
                for fd in (0, 1, 2):
                    os.dup2(null, fd)
                if null > 2:
                    os.close(null)
                supervise(root, directory, sys.argv[2:], lock)
                os._exit(0)
            except BaseException:
                os._exit(1)
        lock.close()
        for _ in range(100):
            time.sleep(0.05)
            try:
                with connect(path) as client:
                    client.sendall(b'ping')
                    if client.recv(32) == b'ready':
                        print('Worktree process started')
                        return
            except OSError:
                pass
        raise RuntimeError('Supervisor did not become ready; inspect control directory')
    if sys.argv[1:] == ['stop']:
        if not path.exists() and not path.is_symlink():
            # A concurrent start may hold the lock before binding its socket.
            flags = os.O_CREAT | os.O_RDWR | getattr(os, 'O_NOFOLLOW', 0)
            with os.fdopen(os.open(directory / 'lock', flags, 0o600), 'r+') as lock:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    raise RuntimeError('Supervisor is starting; retry stop')
                if path.exists() or path.is_symlink():
                    raise RuntimeError('Supervisor changed state; retry stop')
            print('No registered worktree process')
            return
        with connect(path) as client:
            client.sendall(b'stop')
            if client.recv(32) != b'stopped':
                raise RuntimeError('Supervisor did not confirm stop')
        print('Worktree process stopped')
        return
    raise RuntimeError('Usage: worktree-processes.py start COMMAND [ARG...] | stop')


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        print(f'worktree-processes: {error}', file=sys.stderr)
        sys.exit(1)
