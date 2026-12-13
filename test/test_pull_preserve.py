import datetime
import subprocess
import unittest
from unittest.mock import MagicMock, patch

from BetterADBSync.FileSystems.Android import AndroidFileSystem
from BetterADBSync.FileSystems.Base import FileSystem
from BetterADBSync.FileSystems.Local import LocalFileSystem
from BetterADBSync.FileSystems.date_utils import (
    datetime_string_to_posix_timestamp,
    posix_timestamp_to_local_datetime,
)
from BetterADBSync.argparsing import get_cli_args


class ArgParsingPreserveTest(unittest.TestCase):
    def test_pull_default_preserve_false(self):
        args = get_cli_args("desc", "1.0", ["pull", "/sdcard/a", "local"])
        self.assertEqual(args.direction, "pull")
        self.assertFalse(args.preserve)

    def test_pull_subcommand_short_flag(self):
        args = get_cli_args("desc", "1.0", ["pull", "-a", "/sdcard/a", "local"])
        self.assertEqual(args.direction, "pull")
        self.assertTrue(args.preserve)

    def test_pull_subcommand_long_flag(self):
        args = get_cli_args("desc", "1.0", ["pull", "--preserve", "/sdcard/a", "local"])
        self.assertEqual(args.direction, "pull")
        self.assertTrue(args.preserve)

    def test_top_level_short_flag_pull(self):
        args = get_cli_args("desc", "1.0", ["-a", "pull", "/sdcard/a", "local"])
        self.assertEqual(args.direction, "pull")
        self.assertTrue(args.preserve)

    def test_top_level_long_flag_pull(self):
        args = get_cli_args("desc", "1.0", ["--preserve", "pull", "/sdcard/a", "local"])
        self.assertEqual(args.direction, "pull")
        self.assertTrue(args.preserve)

    def test_both_top_level_and_subcommand_flag(self):
        args = get_cli_args("desc", "1.0", ["-a", "pull", "-a", "/sdcard/a", "local"])
        self.assertEqual(args.direction, "pull")
        self.assertTrue(args.preserve)

    def test_push_default_preserve_false(self):
        args = get_cli_args("desc", "1.0", ["push", "local", "/sdcard/a"])
        self.assertEqual(args.direction, "push")
        self.assertFalse(args.preserve)

    def test_push_top_level_flag(self):
        args = get_cli_args("desc", "1.0", ["-a", "push", "local", "/sdcard/a"])
        self.assertEqual(args.direction, "push")
        self.assertTrue(args.preserve)

    def test_push_subcommand_flag_rejected(self):
        with self.assertRaises(SystemExit):
            get_cli_args("desc", "1.0", ["push", "-a", "local", "/sdcard/a"])


class LocalPushFileHerePreserveTest(unittest.TestCase):
    def setUp(self):
        self.fs = LocalFileSystem(["adb"], skip_permission_denied=False)

    @patch("BetterADBSync.FileSystems.Local.subprocess.run")
    def test_pull_without_preserve(self, mock_run):
        self.fs.push_file_here("/sdcard/file.txt", "local/file.txt", show_progress=False, preserve=False)
        mock_run.assert_called_once_with(
            ["adb", "pull", "/sdcard/file.txt", "local/file.txt"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    @patch("BetterADBSync.FileSystems.Local.subprocess.run")
    def test_pull_with_preserve_no_progress(self, mock_run):
        self.fs.push_file_here("/sdcard/file.txt", "local/file.txt", show_progress=False, preserve=True)
        mock_run.assert_called_once_with(
            ["adb", "pull", "-a", "/sdcard/file.txt", "local/file.txt"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    @patch("BetterADBSync.FileSystems.Local.subprocess.check_output")
    def test_pull_with_preserve_and_progress(self, mock_check_output):
        self.fs.push_file_here("/sdcard/file.txt", "local/file.txt", show_progress=True, preserve=True)
        mock_check_output.assert_called_once_with(
            ["adb", "pull", "-a", "/sdcard/file.txt", "local/file.txt"]
        )


class PushTreeHerePreserveTest(unittest.TestCase):
    def _make_fs(self):
        fs = LocalFileSystem(["adb"], skip_permission_denied=False)
        fs.push_file_here = MagicMock()
        fs.utime = MagicMock()
        fs.makedirs = MagicMock()

        src_fs = MagicMock(spec=FileSystem)
        src_fs.join.side_effect = lambda a, b: f"{a}/{b}"
        src_fs.normpath.side_effect = lambda p: p
        return fs, src_fs

    def test_push_tree_here_without_preserve_calls_utime(self):
        fs, src_fs = self._make_fs()
        tree = {
            ".": (1000, 1000),
            "root.txt": (1700000040, 1700000040),
            "sub": {
                ".": (1000, 1000),
                "nested.txt": (1700000100, 1700000100),
            },
        }
        fs.push_tree_here(
            "/sdcard/src",
            ".",
            tree,
            "dst",
            src_fs,
            dry_run=False,
            show_progress=False,
            preserve=False,
        )
        self.assertEqual(fs.push_file_here.call_count, 2)
        for c in fs.push_file_here.call_args_list:
            self.assertEqual(c.kwargs["preserve"], False)
        self.assertEqual(fs.utime.call_count, 2)

    def test_push_tree_here_with_preserve_skips_utime(self):
        fs, src_fs = self._make_fs()
        tree = {
            ".": (1000, 1000),
            "root.txt": (1700000040, 1700000040),
            "sub": {
                ".": (1000, 1000),
                "nested.txt": (1700000100, 1700000100),
            },
        }
        fs.push_tree_here(
            "/sdcard/src",
            ".",
            tree,
            "dst",
            src_fs,
            dry_run=False,
            show_progress=False,
            preserve=True,
        )
        self.assertEqual(fs.push_file_here.call_count, 2)
        for c in fs.push_file_here.call_args_list:
            self.assertEqual(c.kwargs["preserve"], True)
        fs.utime.assert_not_called()


class DateUtilsAndAndroidUtimeTest(unittest.TestCase):
    def test_datetime_string_matches_local_time(self):
        ts = datetime_string_to_posix_timestamp("2025-04-01 12:34")
        expected = datetime.datetime(2025, 4, 1, 12, 34).timestamp()
        self.assertEqual(ts, expected)

    def test_pre_1970_dates_round_trip(self):
        for date_str in ["1969-12-31 00:00", "1900-01-01 00:00"]:
            with self.subTest(date_str=date_str):
                ts = datetime_string_to_posix_timestamp(date_str)
                dt = posix_timestamp_to_local_datetime(ts)
                self.assertEqual(dt.strftime("%Y-%m-%d %H:%M"), date_str)

    def test_invalid_date_raises_value_error(self):
        with self.assertRaises(ValueError):
            datetime_string_to_posix_timestamp("not-a-date")

    def test_android_utime_uses_local_datetime(self):
        fs = AndroidFileSystem.__new__(AndroidFileSystem)
        fs.adb_shell = MagicMock(return_value=iter([]))

        atime_ts = int(datetime_string_to_posix_timestamp("2025-04-01 12:34"))
        mtime_ts = int(datetime_string_to_posix_timestamp("2025-04-02 08:15"))
        fs.utime("/sdcard/test.txt", (atime_ts, mtime_ts))

        expected_atime = posix_timestamp_to_local_datetime(atime_ts).strftime("%Y%m%d%H%M")
        expected_mtime = posix_timestamp_to_local_datetime(mtime_ts).strftime("%Y%m%d%H%M")
        fs.adb_shell.assert_called_once_with(
            ["touch", "-at", expected_atime, "-mt", expected_mtime, "/sdcard/test.txt"]
        )


if __name__ == "__main__":
    unittest.main()
