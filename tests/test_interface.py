import re
from tests.test_foundation import HTTPTestCase


class InterfaceTests(HTTPTestCase):
    def interface_assets(self):
        """Return the built page and the script and stylesheet bundles it references."""
        with self.opener.open(self.url + '/', timeout=5) as response:
            html = response.read().decode('utf-8')
        scripts = re.findall(r'src="(/static/assets/[^"]+\.js)"', html)
        styles = re.findall(r'href="(/static/assets/[^"]+\.css)"', html)
        self.assertTrue(scripts and styles)
        return html, scripts, styles

    def test_interface_assets_and_api_docs_remain_available(self):
        html, scripts, styles = self.interface_assets()
        self.assertIn('IT服务平台', html)
        bundle = ''
        for path, content_type in [('/', 'text/html')] + [(path, 'javascript') for path in scripts] + [(path, 'text/css') for path in styles]:
            with self.opener.open(self.url + path, timeout=5) as response:
                self.assertEqual(response.status, 200)
                self.assertIn(content_type, response.headers['Content-Type'])
                expected_cache = 'public, max-age=31536000, immutable' if path.startswith('/static/assets/') else 'no-cache'
                self.assertEqual(response.headers['Cache-Control'], expected_cache)
                self.assertEqual(response.headers['X-Content-Type-Options'], 'nosniff')
                self.assertIn("script-src 'self'", response.headers['Content-Security-Policy'])
                body = response.read().decode('utf-8')
                if path != '/':
                    bundle += body
        # The page is a compiled single-page app, so form markers live in the script bundle.
        for path in re.findall(r'import\("\./([^"]+\.js)"\)', bundle):
            with self.opener.open(self.url + '/static/assets/' + path, timeout=5) as response:
                bundle += response.read().decode('utf-8')
        for marker in ('expected_version', '提单人信息', '提单人部门', '提单人邮箱',
                       '桐庐', 'IT工程师', 'MORE_HIGH', 'HIGH', 'MEDIUM', 'LOW', '/api/v1/conversations',
                       '/api/v1/tickets/export?', '@media'):
            self.assertIn(marker, bundle)
        with self.opener.open(self.url + '/docs', timeout=5) as response:
            self.assertEqual(response.status, 200)
            self.assertIsNone(response.headers.get('Content-Security-Policy'))
            self.assertIn('SwaggerUIBundle', response.read().decode('utf-8'))
        self.assertEqual(self.request('/api/v1/tickets')[0], 401)

    def test_static_mount_cannot_serve_application_source(self):
        for path in ('/static/main.py', '/static/../main.py', '/static/%2e%2e/database.py'):
            self.assertEqual(self.request(path)[0], 404)
