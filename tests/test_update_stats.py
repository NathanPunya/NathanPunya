import io
import importlib.util
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import Mock, patch

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "update-stats.py"
SPEC = importlib.util.spec_from_file_location("update_stats", SCRIPT)
update_stats = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(update_stats)


class FetchTests(unittest.TestCase):
    @patch.object(update_stats.time, "sleep")
    @patch.object(update_stats.urllib.request, "urlopen")
    def test_retries_bad_gateway_then_succeeds(self, urlopen, sleep):
        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=None)
        response.read.return_value = b"<svg>ok</svg>"
        bad_gateway = urllib.error.HTTPError(
            "https://example.test/card",
            502,
            "Bad Gateway",
            {},
            io.BytesIO(),
        )
        urlopen.side_effect = [bad_gateway, response]

        result = update_stats.fetch("https://example.test/card")

        self.assertEqual(result, "<svg>ok</svg>")
        self.assertEqual(urlopen.call_count, 2)
        sleep.assert_called_once_with(1)

    @patch.object(update_stats.urllib.request, "urlopen")
    def test_does_not_retry_not_found(self, urlopen):
        not_found = urllib.error.HTTPError(
            "https://example.test/card",
            404,
            "Not Found",
            {},
            io.BytesIO(),
        )
        urlopen.side_effect = not_found

        with self.assertRaises(urllib.error.HTTPError):
            update_stats.fetch("https://example.test/card")

        self.assertEqual(urlopen.call_count, 1)
