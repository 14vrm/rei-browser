"""Sanity checks for the incremental measurements. No live browser required."""
import unittest
from unittest.mock import patch

from sweep import guard, M, POINTS, verify


class SweepChecks(unittest.TestCase):
    def test_identity_and_count(self):
        for n in POINTS:
            state=dict(loaded=n,discarded=0,ids=list(map(str,reversed(range(n)))))
            self.assertTrue(verify(state,n))
            self.assertFalse(verify(dict(state,discarded=1),n))
            self.assertFalse(verify(dict(state,loaded=n+1),n))
            if n>1:
                self.assertFalse(verify(dict(state,ids=["0"]*n),n))

    @patch("sweep.psutil.swap_memory")
    @patch("sweep.psutil.virtual_memory")
    def test_memory_pressure(self, ram, swap):
        ram.return_value.total=8192*M
        ram.return_value.available=768*M
        swap.return_value.free=4096*M
        with self.assertRaises(MemoryError):
            guard()
        ram.return_value.available=2048*M
        guard()
        swap.return_value.free=900*M
        with self.assertRaises(MemoryError):
            guard()


if __name__ == "__main__":
    unittest.main()
