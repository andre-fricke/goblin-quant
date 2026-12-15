"""Process-owned macOS idle sleep assertion. No changes to system preferences."""

import ctypes as c
import logging


class MacPower:
    def __init__(self):
        ptr, uint = c.c_void_p, c.c_uint32
        self.io = c.CDLL("/System/Library/Frameworks/IOKit.framework/IOKit")
        self.cf = c.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
        for fn, result, args in (
            (self.cf.CFStringCreateWithCString, ptr, [ptr, c.c_char_p, uint]),
            (self.cf.CFRelease, None, [ptr]),
            (self.cf.CFEqual, c.c_ubyte, [ptr, ptr]),
            (self.io.IOPSCopyPowerSourcesInfo, ptr, []),
            (self.io.IOPSGetProvidingPowerSourceType, ptr, [ptr]),
            (self.io.IOPMAssertionCreateWithName, c.c_int, [ptr, uint, ptr, c.POINTER(uint)]),
            (self.io.IOPMAssertionRelease, c.c_int, [uint]),
        ):
            fn.argtypes, fn.restype = args, result

    def string(self, value):
        ref = self.cf.CFStringCreateWithCString(None, value, 0x08000100)
        if not ref:
            raise MemoryError()
        return ref

    def plugged_in(self):
        info = self.io.IOPSCopyPowerSourcesInfo()
        if not info:
            raise OSError("Power information unavailable")
        try:
            source = self.io.IOPSGetProvidingPowerSourceType(info)
            if not source:
                raise OSError("Unknown power source")
            ac = self.string(b"AC Power")
            try:
                return bool(self.cf.CFEqual(source, ac))
            finally:
                self.cf.CFRelease(ac)
        finally:
            self.cf.CFRelease(info)

    def acquire(self):
        handle = c.c_uint32()
        kind = self.string(b"PreventUserIdleSystemSleep")
        try:
            reason = self.string(b"GoblinQuant hourly market imports")
            try:
                status = self.io.IOPMAssertionCreateWithName(kind, 255, reason, c.byref(handle))
                if status:
                    raise OSError(status, "Cannot prevent idle sleep")
                return handle.value
            finally:
                self.cf.CFRelease(reason)
        finally:
            self.cf.CFRelease(kind)

    def release(self, handle):
        status = self.io.IOPMAssertionRelease(handle)
        if status:
            raise OSError(status, "Cannot release idle sleep assertion")


class KeepAwake:
    def __init__(self, factory=MacPower):
        self.factory = factory
        self.power = None
        self.handle = None
        self.failed = False

    def refresh(self, enabled):
        error = False
        active = False
        try:
            if enabled:
                if self.power is None:
                    self.power = self.factory()
                active = self.power.plugged_in()
                if active and self.handle is None:
                    self.handle = self.power.acquire()
        except Exception:
            if not self.failed:
                logging.exception("Could not check or prevent idle sleep")
            error = True
        if not active and self.handle is not None:
            try:
                self.power.release(self.handle)
                self.handle = None
            except Exception:
                if not self.failed:
                    logging.exception("Could not release idle sleep assertion")
                error = True
        self.failed = error
        if error:
            return "Release pending" if self.handle is not None else "Unavailable"
        if not enabled:
            return "Off"
        return "Active" if active else "Waiting for AC power"
