import unittest
from unittest.mock import patch

from examples import operations


class PreviewTest(unittest.TestCase):
    @patch("examples.operations.CasperLab")
    @patch("builtins.print")
    def test_preview(self, output, client):
        for name in operations.SAMPLES:
            with patch("sys.argv", ["operations", name]):
                operations.main()
        client.assert_not_called()
        self.assertEqual(len(operations.SAMPLES), output.call_count)
