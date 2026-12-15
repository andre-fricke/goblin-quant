"""Use the login Keychain directly. No token in subprocess arguments or defaults."""
import ctypes as c
from exchange import Blocked, REPO


def token(value=None):
    service, account = b"com.goblinquant.desktop.sync", REPO.encode()
    security = c.CDLL("/System/Library/Frameworks/Security.framework/Security")
    core = c.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    item, data, size = c.c_void_p(), c.c_void_p(), c.c_uint32()
    key = (None, len(service), service, len(account), account)
    status = security.SecKeychainFindGenericPassword(*key, c.byref(size), c.byref(data), c.byref(item))
    try:
        if status == -25300 and value is not None:
            if not value:
                return
            raw = value.encode("ascii")
            status = security.SecKeychainAddGenericPassword(*key, len(raw), raw, None)
        elif status == 0:
            if value is None:
                return c.string_at(data, size.value).decode("ascii")
            if value:
                raw = value.encode("ascii")
                status = security.SecKeychainItemModifyAttributesAndData(item, None, len(raw), raw)
            else:
                status = security.SecKeychainItemDelete(item)
        if status:
            raise Blocked("Keychain unavailable · check GitHub Sync")
    finally:
        if data:
            security.SecKeychainItemFreeContent(None, data)
        if item:
            core.CFRelease(item)
