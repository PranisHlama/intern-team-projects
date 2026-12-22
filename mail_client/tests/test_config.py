"""Tests for process-environment configuration loading."""
import os

from odoo.tests.common import TransactionCase, tagged

from ..providers.runtime import server_configuration, configuration, ProviderError


@tagged('post_install', '-at_install', 'mail_client_config')
class TestConfigLoading(TransactionCase):

    CONFIG_KEYS = (
        'MC_ENCRYPTION_KEY', 'MC_BASE_URL',
        'MC_GMAIL_CLIENT_ID', 'MC_GMAIL_CLIENT_SECRET',
        'MC_OUTLOOK_CLIENT_ID', 'MC_OUTLOOK_CLIENT_SECRET', 'MC_OUTLOOK_TENANT',
    )

    def setUp(self):
        super().setUp()
        self.original_env = {key: os.environ.get(key) for key in self.CONFIG_KEYS}
        for key in self.CONFIG_KEYS:
            os.environ.pop(key, None)

    def tearDown(self):
        for key, value in self.original_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        super().tearDown()

    def _make_fernet_key(self):
        from cryptography.fernet import Fernet
        return Fernet.generate_key().decode()

    def _set_base_config(self, base_url='https://odoo.example.com'):
        os.environ['MC_ENCRYPTION_KEY'] = self._make_fernet_key()
        os.environ['MC_BASE_URL'] = base_url

    def test_server_configuration_reads_environment(self):
        self._set_base_config()

        result = server_configuration()

        self.assertEqual(result['encryption_key'], os.environ['MC_ENCRYPTION_KEY'])
        self.assertEqual(result['base_url'], 'https://odoo.example.com')
        self.assertEqual(result['_source'], 'environment')

    def test_missing_encryption_key_raises(self):
        os.environ['MC_BASE_URL'] = 'https://odoo.example.com'
        with self.assertRaises(ProviderError) as cm:
            server_configuration()
        self.assertIn('MC_ENCRYPTION_KEY', str(cm.exception))

    def test_invalid_fernet_key_raises(self):
        os.environ['MC_ENCRYPTION_KEY'] = 'not-a-valid-key'
        os.environ['MC_BASE_URL'] = 'https://odoo.example.com'
        with self.assertRaises(ProviderError) as cm:
            server_configuration()
        self.assertIn('Invalid encryption key format', str(cm.exception))

    def test_missing_base_url_raises(self):
        os.environ['MC_ENCRYPTION_KEY'] = self._make_fernet_key()
        with self.assertRaises(ProviderError) as cm:
            server_configuration()
        self.assertIn('MC_BASE_URL', str(cm.exception))

    def test_invalid_base_url_raises(self):
        self._set_base_config('http://example.com')
        with self.assertRaises(ProviderError) as cm:
            server_configuration()
        self.assertIn('must be HTTPS', str(cm.exception))

    def test_base_url_with_path_is_rejected(self):
        self._set_base_config('https://odoo.example.com/odoo')
        with self.assertRaises(ProviderError) as cm:
            server_configuration()
        self.assertIn('must not contain credentials, path', str(cm.exception))

    def test_localhost_allowed(self):
        self._set_base_config('http://localhost:8069')
        self.assertEqual(server_configuration()['base_url'], 'http://localhost:8069')

    def test_gmail_configuration_reads_environment(self):
        self._set_base_config()
        os.environ['MC_GMAIL_CLIENT_ID'] = 'gmail-client-id'
        os.environ['MC_GMAIL_CLIENT_SECRET'] = 'gmail-secret'

        result = configuration('gmail')

        self.assertEqual(result['client_id'], 'gmail-client-id')
        self.assertEqual(result['client_secret'], 'gmail-secret')
        self.assertEqual(result['redirect_uri'], 'https://odoo.example.com/mail/oauth/callback')
        self.assertEqual(result['tenant'], 'common')
        self.assertEqual(result['_source'], 'environment')

    def test_outlook_configuration_reads_environment(self):
        self._set_base_config()
        os.environ['MC_OUTLOOK_CLIENT_ID'] = 'outlook-client-id'
        os.environ['MC_OUTLOOK_CLIENT_SECRET'] = 'outlook-secret'
        os.environ['MC_OUTLOOK_TENANT'] = 'my-tenant'

        result = configuration('outlook')

        self.assertEqual(result['client_id'], 'outlook-client-id')
        self.assertEqual(result['client_secret'], 'outlook-secret')
        self.assertEqual(result['redirect_uri'], 'https://odoo.example.com/mail/oauth/callback')
        self.assertEqual(result['tenant'], 'my-tenant')

    def test_outlook_tenant_defaults_to_common(self):
        self._set_base_config()
        os.environ['MC_OUTLOOK_CLIENT_ID'] = 'outlook-client-id'
        os.environ['MC_OUTLOOK_CLIENT_SECRET'] = 'outlook-secret'
        self.assertEqual(configuration('outlook')['tenant'], 'common')

    def test_missing_provider_credentials_raise(self):
        self._set_base_config()
        with self.assertRaises(ProviderError) as cm:
            configuration('gmail')
        self.assertIn('Gmail OAuth not configured', str(cm.exception))

    def test_invalid_provider_raises(self):
        with self.assertRaises(ProviderError) as cm:
            configuration('invalid')
        self.assertIn('available only for Gmail and Outlook', str(cm.exception))
