"""Read per-process Windows GPU counters. Unavailable counters stay null."""
import ctypes as c
import os
import re


class Value(c.Structure):
    _fields_ = [("status", c.c_uint32), ("value", c.c_double)]


class Item(c.Structure):
    _fields_ = [("name", c.c_wchar_p), ("data", Value)]


class GPU:
    def __init__(self):
        self.query = c.c_void_p()
        self.counters = {}
        if os.name != "nt":
            return
        self.api = c.windll.pdh
        if self.api.PdhOpenQueryW(None, 0, c.byref(self.query)):
            return
        for key, path in [
            ("sharedBytes", r"\GPU Process Memory(*)\Shared Usage"),
            ("decodePercent", r"\GPU Engine(*)\Utilization Percentage"),
        ]:
            handle = c.c_void_p()
            if not self.api.PdhAddEnglishCounterW(self.query, path, 0, c.byref(handle)):
                self.counters[key] = handle
        self.api.PdhCollectQueryData(self.query)

    def close(self):
        if self.query.value:
            self.api.PdhCloseQuery(self.query)
            self.query.value = None

    def sample(self, root):
        if not self.query.value or self.api.PdhCollectQueryData(self.query):
            return {}
        pids = {root.pid, *(p.pid for p in root.children(recursive=True))}
        out = {}
        for key, counter in self.counters.items():
            size, count = c.c_uint32(), c.c_uint32()
            get = self.api.PdhGetFormattedCounterArrayW
            args = (counter, 0x200, c.byref(size), c.byref(count))
            get(*args, None)
            if not size.value:
                continue
            buf = c.create_string_buffer(size.value)
            if get(*args, buf):
                continue
            values = []
            for item in (Item * count.value).from_buffer(buf):
                name = item.name or ""
                match = re.match(r"pid_(\d+)_", name)
                if not match or int(match[1]) not in pids or item.data.status > 1:
                    continue
                if key == "sharedBytes" or "engtype_VideoDecode" in name:
                    values.append(item.data.value)
            out[key] = sum(values) if values else None
        return out
