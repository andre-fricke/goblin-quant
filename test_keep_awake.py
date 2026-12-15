import unittest
from unittest.mock import Mock

from keep_awake import KeepAwake


class KeepAwakeTests(unittest.TestCase):
    def setUp(self):
        self.power = Mock()
        self.power.plugged_in.return_value = True
        self.power.acquire.return_value = 41
        self.factory = Mock(return_value=self.power)
        self.guard = KeepAwake(self.factory)

    def test_opt_in_and_idempotent_shutdown(self):
        self.assertEqual(self.guard.refresh(False), "Off")
        self.factory.assert_not_called()
        for _ in range(3):
            self.assertEqual(self.guard.refresh(True), "Active")
        self.power.acquire.assert_called_once()
        for _ in range(2):
            self.assertEqual(self.guard.refresh(False), "Off")
        self.power.release.assert_called_once_with(41)

    def test_unplug_and_reconnect(self):
        self.power.plugged_in.side_effect = [False, True, False, False, True]
        waiting = "Waiting for AC power"
        self.assertEqual([self.guard.refresh(True) for _ in range(5)],
                         [waiting, "Active", waiting, waiting, "Active"])
        self.assertEqual(self.power.acquire.call_count, 2)
        self.power.release.assert_called_once_with(41)

    def test_unknown_power_releases(self):
        self.guard.refresh(True)
        self.power.plugged_in.side_effect = OSError()
        with self.assertLogs(level="ERROR"):
            self.assertEqual(self.guard.refresh(True), "Unavailable")
        self.power.release.assert_called_once_with(41)

    def test_retry_acquisition(self):
        self.power.acquire.side_effect = [OSError(), 42]
        with self.assertLogs(level="ERROR"):
            self.assertEqual(self.guard.refresh(True), "Unavailable")
        self.assertEqual(self.guard.refresh(True), "Active")
        self.guard.refresh(False)
        self.power.release.assert_called_once_with(42)

    def test_retry_release(self):
        self.guard.refresh(True)
        self.power.release.side_effect = [OSError(), None]
        with self.assertLogs(level="ERROR"):
            self.assertEqual(self.guard.refresh(False), "Release pending")
        self.assertEqual(self.guard.refresh(False), "Off")
        self.assertIsNone(self.guard.handle)
