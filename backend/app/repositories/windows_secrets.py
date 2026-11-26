"""Windows machine DPAPI; secrecy also requires the caller's restrictive file ACL."""
import ctypes as c
from ctypes import wintypes as w

class Blob(c.Structure):
    _fields_ = [('size', w.DWORD), ('data', c.POINTER(c.c_ubyte))]

def transform(data, protect=False):
    if not isinstance(data, bytes) or not 0 < len(data) <= 65536:
        raise ValueError('Invalid protected configuration size')
    crypt = c.WinDLL('crypt32', use_last_error=True)
    kernel = c.WinDLL('kernel32', use_last_error=True)
    function = crypt.CryptProtectData if protect else crypt.CryptUnprotectData
    function.argtypes = [c.POINTER(Blob), c.c_void_p, c.c_void_p, c.c_void_p,
                         c.c_void_p, w.DWORD, c.POINTER(Blob)]
    function.restype = w.BOOL
    kernel.LocalFree.argtypes = [c.c_void_p]
    kernel.LocalFree.restype = c.c_void_p
    buffer = (c.c_ubyte * len(data)).from_buffer_copy(data)
    source, output = Blob(len(data), buffer), Blob()
    # UI_FORBIDDEN; machine scope permits a dedicated service identity to decrypt.
    if not function(c.byref(source), None, None, None, None,
                    5 if protect else 1, c.byref(output)):
        raise RuntimeError('Windows protected configuration unavailable')
    try:
        return c.string_at(output.data, output.size)
    finally:
        if output.data:
            c.memset(output.data, 0, output.size)
            kernel.LocalFree(output.data)
        c.memset(buffer, 0, len(data))
