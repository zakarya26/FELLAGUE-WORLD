import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

class FleetDashboardAssetTests(unittest.TestCase):
    def test_dashboard_assets_exist(self):
        for name in ('index.html', 'app.css', 'app.js'):
            self.assertTrue((ROOT / 'dashboard' / name).is_file(), name)

    def test_token_is_memory_only_and_dom_rendering_is_safe(self):
        js = (ROOT / 'dashboard' / 'app.js').read_text(encoding='utf-8')
        self.assertIn("let bearer = ''", js)
        self.assertIn("$('token').value = ''", js)
        self.assertNotIn('localStorage', js)
        self.assertNotIn('sessionStorage', js)
        self.assertNotIn('innerHTML', js)
        self.assertIn('textContent', js)
        self.assertIn("credentials: 'omit'", js)
        self.assertIn("redirect: 'error'", js)

    def test_admin_actions_require_confirmation(self):
        js = (ROOT / 'dashboard' / 'app.js').read_text(encoding='utf-8')
        self.assertIn('window.confirm', js)
        self.assertIn("'/v1/admin/actions'", js)
        self.assertIn("'X-Admin-Id'", js)

    def test_dashboard_documents_https_and_operator_scope(self):
        html = (ROOT / 'dashboard' / 'index.html').read_text(encoding='utf-8')
        self.assertIn('Secure operator session', html)
        self.assertIn('HTTPS', html)
        self.assertIn('does not select player regions', html)

if __name__ == '__main__':
    unittest.main()
