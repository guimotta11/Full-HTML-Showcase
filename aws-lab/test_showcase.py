"""Offline checks for the showcase publisher and CloudFront function."""

from html.parser import HTMLParser
from io import BytesIO
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import Mock, call, patch

from cfnlint.decode import decode

import showcase


class LocalLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths = set()

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name in ("href", "src") and value and value.startswith("/"):
                self.paths.add(value)


class ShowcaseTests(unittest.TestCase):
    def test_published_files_and_navigation(self):
        files = showcase.site_files()
        self.assertIn("404.html", files)
        for name, body in files.items():
            with self.subTest(file=name):
                if name.endswith(".png"):
                    self.assertTrue(body.startswith(b"\x89PNG\r\n\x1a\n"))
                    continue
                links = LocalLinks()
                links.feed(body.decode("utf-8"))
                for path in links.paths:
                    self.assertIn(showcase.ROUTES.get(path, path[1:]), files)
                if name == "index.html":
                    self.assertTrue((set(showcase.ROUTES) - {"/"}) <= links.paths)
                    self.assertTrue({"/" + key for key in files if key.endswith(".png")} <= links.paths)

    def test_cloudfront_routes(self):
        template, errors = decode(str(Path(__file__).with_name("template.yaml")))
        self.assertFalse(errors, errors)
        source = template["Resources"]["Routes"]["Properties"]["FunctionCode"]
        expected = {"/": "/", "/missing-page": "/missing-page", "/index.html": "/index.html"}
        for route, key in showcase.ROUTES.items():
            if route != "/":
                expected[route] = expected[route + "/"] = "/" + key

        # Run the exact viewer-request handler from the template in Node.js.
        script = source + """
        const paths = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
        const results = paths.map(uri => handler({request: {uri}}).uri);
        console.log(JSON.stringify(results));
        """
        result = subprocess.run(
            ["node", "-e", script], input=json.dumps(list(expected)),
            text=True, stdout=subprocess.PIPE, check=True, timeout=10,
        )
        self.assertEqual(json.loads(result.stdout), list(expected.values()))

    @patch.object(showcase, "check_content")
    def test_restore_after_failed_update_check(self, check_content):
        original = showcase.site_files()["index.html"]
        s3, cloudfront = Mock(), Mock()
        s3.get_object.return_value = {"VersionId": "v1", "Body": BytesIO(original)}
        s3.put_object.return_value = {"VersionId": "v2"}
        s3.copy_object.return_value = {"VersionId": "v3"}
        cloudfront.create_invalidation.return_value = {"Invalidation": {"Id": "test"}}
        check_content.side_effect = [RuntimeError("Update check failed"), None, None]

        url = "https://example.test"
        with self.assertRaisesRegex(RuntimeError, "Update check failed"):
            showcase.test_release(s3, cloudfront, "bucket", "distribution", url, original)

        s3.copy_object.assert_called_once_with(
            Bucket="bucket", Key="index.html",
            CopySource={"Bucket": "bucket", "Key": "index.html", "VersionId": "v1"},
            MetadataDirective="COPY",
        )
        invalidations = cloudfront.create_invalidation.call_args_list
        self.assertEqual(len(invalidations), 2)
        for request in invalidations:
            self.assertEqual(request.kwargs["InvalidationBatch"]["Paths"]["Items"], ["/", "/index.html"])
        self.assertEqual(check_content.call_args_list[-2:], [
            call(url + "/", original), call(url + "/index.html", original),
        ])
