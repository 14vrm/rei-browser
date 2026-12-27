"""Sanity checks for the incremental measurements. No live browser required."""
import unittest
from unittest.mock import patch

from playback import validate
from sweep import guard, M, POINTS, verify


class SweepChecks(unittest.TestCase):
    def test_playback_window(self):
        start = dict(t=0, state=dict(expected=True, title=True, ad=False,
                    height=720, time=4, frames=25), info=dict(rate=1, codec="avc"))
        end = dict(start, t=121, state=dict(start["state"],time=124,frames=3625))
        self.assertTrue(validate([start,end],720))
        self.assertFalse(validate([start,end],1080))
        self.assertFalse(validate([start,dict(end,t=119)],720))
        for change in [dict(ad=True), dict(time=123), dict(frames=25), dict(title=False)]:
            self.assertFalse(validate([start,dict(end,state={**end["state"],**change})],720))
        for change in [dict(hidden=True), dict(rate=2), dict(codec="vp9")]:
            self.assertFalse(validate([start,dict(end,info={**end["info"],**change})],720))

    def test_identity_and_count(self):
        for n in POINTS:
            state=dict(loaded=n,discarded=0,ids=list(map(str,reversed(range(n)))))
            self.assertTrue(verify(state,n))
            self.assertFalse(verify(dict(state,discarded=1),n))
            self.assertFalse(verify(dict(state,loaded=n+1),n))
            if n>1:
                self.assertFalse(verify(dict(state,ids=["0"]*n),n))

    @patch("sweep.commit_headroom")
    @patch("sweep.psutil.virtual_memory")
    def test_memory_pressure(self, ram, swap):
        ram.return_value.total=8192*M
        ram.return_value.available=768*M
        swap.return_value=4096*M
        with self.assertRaises(MemoryError):
            guard()
        ram.return_value.available=2048*M
        guard()
        swap.return_value=900*M
        with self.assertRaises(MemoryError):
            guard()


if __name__ == "__main__":
    unittest.main()
