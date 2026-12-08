"""The default policy lookup stays stable across owner transfers."""

import io
import unittest
import urllib.error
from unittest.mock import patch

from scripts import policy_conformance as policy


class PolicyTransportTests(unittest.TestCase):
    def test_default_reads_raw_manifest_by_repository_id(self):
        with patch.object(policy.urllib.request, "urlopen", return_value=io.BytesIO(b"workspace: example\n")) as get:
            self.assertEqual(policy._load(policy.DEFAULT_CANONICAL), "workspace: example\n")
        request = get.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.github.com/repositories/1283289310/contents/nornyx.workspace.yaml?ref=main")
        self.assertEqual(request.get_method(), "GET")
        self.assertEqual(request.get_header("Accept"), "application/vnd.github.raw+json")
        self.assertIsNone(request.get_header("Authorization"))
        self.assertEqual(get.call_args.kwargs, {"timeout": 30})

    def test_explicit_url_is_not_sent_the_github_accept_header(self):
        custom = "https://example.test/manifest.yaml"
        with patch.object(policy.urllib.request, "urlopen", return_value=io.BytesIO(b"custom")) as get:
            self.assertEqual(policy._load(custom), "custom")
        get.assert_called_once_with(custom, timeout=30)

    def test_explicit_local_file_does_not_use_network(self):
        with patch.object(policy.Path, "read_text", return_value="local") as read:
            with patch.object(policy.urllib.request, "urlopen") as get:
                self.assertEqual(policy._load("local.yaml"), "local")
        read.assert_called_once_with(encoding="utf-8")
        get.assert_not_called()

    def test_default_fetch_failure_does_not_retry_an_owner_url(self):
        error = urllib.error.HTTPError(policy.DEFAULT_CANONICAL, 404, "missing", {}, None)
        with patch.object(policy.urllib.request, "urlopen", side_effect=error) as get:
            with self.assertRaises(urllib.error.HTTPError):
                policy._load(policy.DEFAULT_CANONICAL)
        self.assertEqual(get.call_count, 1)
