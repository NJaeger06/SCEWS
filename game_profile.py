"""Find the profile belonging to the local game telemetry listener on Windows."""
import ctypes
from ctypes import wintypes
from pathlib import Path
import socket
import struct
import xml.etree.ElementTree as ET

from telemetry_decoder import valid_passphrase


def listener_image(port=2942):
    """Resolve only the owner of the IPv4 loopback listener. Never guess a drive."""
    table = ctypes.WinDLL("iphlpapi").GetExtendedTcpTable
    table.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD),
                      wintypes.BOOL, wintypes.DWORD, ctypes.c_int, wintypes.DWORD]
    table.restype = wintypes.DWORD
    size = wintypes.DWORD()
    # TCP_TABLE_OWNER_PID_LISTENER contains six DWORDs per MIB_TCPROW_OWNER_PID.
    for _ in range(3):
        buf = ctypes.create_string_buffer(size.value) if size.value else None
        result = table(buf, ctypes.byref(size), False, socket.AF_INET, 3, 0)
        if result == 0 and buf is not None:
            break
        if result != 122:  # ERROR_INSUFFICIENT_BUFFER
            return None
    else:
        return None

    count, = struct.unpack_from("<I", buf)
    owners = set()
    for i in range(count):
        _, ip, local_port, _, _, pid = struct.unpack_from("<I4sIIII", buf, 4 + 24*i)
        if socket.ntohs(local_port & 0xffff) == port and ip in (
                socket.inet_aton("127.0.0.1"), socket.inet_aton("0.0.0.0")):
            owners.add(pid)
    if len(owners) != 1:
        return None
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    kernel.QueryFullProcessImageNameW.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.OpenProcess(0x1000, False, owners.pop())  # limited query only
    if not handle:
        return None
    try:
        length = wintypes.DWORD(32768)
        path = ctypes.create_unicode_buffer(length.value)
        if kernel.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(length)):
            return Path(path.value)
        return None
    finally:
        kernel.CloseHandle(handle)


def profile_passphrase(image):
    """Read the documented game telemetry setting, never login or launcher data."""
    if (image is None or image.name.lower() != "starcitizen.exe"
            or image.parent.name.lower() != "bin64"):
        return None
    path = image.parent.parent / "USER/Client/0/Profiles/default/attributes.xml"
    try:
        with path.open("rb") as stream:
            data = stream.read(1024 * 1024 + 1)
        if len(data) > 1024 * 1024 or b"<!DOCTYPE" in data.upper():
            return None
        root = ET.fromstring(data)
        matches = root.findall("./Attr[@name='GameTelemetryPassphrase']")
        if root.tag == "Attributes" and len(matches) == 1:
            value = matches[0].get("value", "")
            if valid_passphrase(value):
                return value
    except (OSError, ET.ParseError, LookupError, ValueError):
        pass  # profile may not exist yet or the game may still be writing it
    return None


class AutoConnect:
    """Never resend a rejected value. Keep only a process-local comparison token."""
    def __init__(self):
        self.rejected = None

    def retrieve(self):
        try:
            image = listener_image()
        except OSError:
            image = None
        value = profile_passphrase(image)
        if value is None:
            return None, "Auto Connect - profile unavailable. Use Telemetry for manual entry."
        if hash(value) == self.rejected:
            return None, "Passphrase rejected - waiting for a new game passphrase."
        return value, None
