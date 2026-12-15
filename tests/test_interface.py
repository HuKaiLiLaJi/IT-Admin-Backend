import re
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from tests.test_foundation import HTTPTestCase


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class InterfaceTests(HTTPTestCase):
    def interface_assets(self):
        """Return the built page and the script (entry and preloaded chunks) and stylesheet bundles it references."""
        with self.opener.open(self.url + '/', timeout=5) as response:
            html = response.read().decode('utf-8')
        scripts = re.findall(r'(?:src|href)="(/static/assets/[^"]+\.js)"', html)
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
                self.assertIn('frame-src https://login.work.weixin.qq.com;', response.headers['Content-Security-Policy'])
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

    def test_mobile_pages_and_device_redirect(self):
        opener = build_opener(ProxyHandler({}), NoRedirect())

        def get(path, headers=None):
            try:
                response = opener.open(Request(self.url + path, headers=headers or {}), timeout=5)
            except HTTPError as error:
                response = error
            with response:
                return response.status, response.headers, response.read().decode('utf-8')

        phone = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 wxwork/4.1.30'
        android = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/131.0 Mobile Safari/537.36'
        desktop = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36 wxwork/4.1.30'
        for agent in (phone, android):
            status, headers, _ = get('/', {'User-Agent': agent})
            self.assertEqual((status, headers['Location']), (302, '/m/'))
            self.assertIn('User-Agent', headers['Vary'])
        # The WeCom desktop client and an explicit choice of the desktop pages keep "/".
        self.assertEqual(get('/', {'User-Agent': desktop})[0], 200)
        self.assertEqual(get('/', {'User-Agent': phone, 'Cookie': 'it_admin_ui=web'})[0], 200)
        self.assertEqual(get('/', {'User-Agent': desktop, 'Cookie': 'it_admin_ui=m'})[1]['Location'], '/m/')
        self.assertEqual(get('/m')[1]['Location'], '/m/')
        status, headers, html = get('/m/', {'User-Agent': desktop})
        self.assertEqual(status, 200)
        self.assertEqual(headers['Cache-Control'], 'no-cache')
        self.assertIn("script-src 'self'", headers['Content-Security-Policy'])
        self.assertIn('viewport-fit=cover', html)
        scripts = re.findall(r'(?:src|href)="(/static/assets/[^"]+\.js)"', html)
        self.assertTrue(scripts)
        # The mobile pages load Vant and never the desktop component library.
        self.assertFalse([path for path in scripts if 'tdesign' in path])
        bundle = ''.join(get(path)[2] for path in scripts)
        for marker in ('/api/v1/conversations', 'expected_version', '提单人信息', '我处理中', 'ui=m', 'it_admin_ui'):
            self.assertIn(marker, bundle)

    def test_static_mount_cannot_serve_application_source(self):
        for path in ('/static/main.py', '/static/../main.py', '/static/%2e%2e/database.py'):
            self.assertEqual(self.request(path)[0], 404)
