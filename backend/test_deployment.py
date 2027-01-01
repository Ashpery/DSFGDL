"""Deployment-specific regression tests for the Render runtime configuration."""
import os
import unittest
from unittest.mock import patch

from server import parse_args


class RenderRuntimeTests(unittest.TestCase):
    def test_render_port_takes_precedence_over_local_port(self):
        with patch.dict(os.environ, {"PORT": "10000", "DSFGDL_PORT": "8765"}, clear=False):
            args = parse_args([])
        self.assertEqual(args.port, 10000)

    def test_local_port_is_used_when_render_port_is_absent(self):
        with patch.dict(os.environ, {"DSFGDL_PORT": "9123"}, clear=True):
            args = parse_args([])
        self.assertEqual(args.port, 9123)

    def test_host_can_be_configured_for_render(self):
        with patch.dict(os.environ, {"DSFGDL_HOST": "0.0.0.0"}, clear=False):
            args = parse_args([])
        self.assertEqual(args.host, "0.0.0.0")


if __name__ == "__main__":
    unittest.main()
