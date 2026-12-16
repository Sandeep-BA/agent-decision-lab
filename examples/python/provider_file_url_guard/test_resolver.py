"""Tests for the attachment resolver, plus an optional check of installed pydantic-ai-slim.
Author: Sandeep Belgavi. Run: python -m unittest -v"""
import importlib.util
import unittest

from resolver import Attachment, resolve_attachments

STORE = {
    'att-1': Attachment('att-1', 'jenya', 'files/case-9301-invoice'),
    'att-2': Attachment('att-2', 'tanishka', 'files/case-9302-photo'),
}
REFUSED = [
    'https://generativelanguage.googleapis.com/v1beta/files/case-9302-photo',
    'https://generativelanguage.googleapis.com/upload/v1beta/files/case-9302-photo',
    'files/case-9302-photo',
    'https://storage.googleapis.com/belgavi-books-private/covers/9302.png',
    'gs://belgavi-books-private/covers/9302.png',
    's3://belgavi-books-private/covers/9302.png',
    'file:///etc/hosts',
    'http://example.org/returns-policy.pdf',
]


class ResolverTest(unittest.TestCase):
    def test_public_https_url_passes(self):
        url = 'https://example.org/catalogue/returns-policy.pdf'
        self.assertEqual(resolve_attachments('jenya', [{'url': url}], STORE), [url])

    def test_provider_references_and_other_schemes_are_refused(self):
        for url in REFUSED:
            with self.assertRaises(PermissionError, msg=url):
                resolve_attachments('jenya', [{'url': url}], STORE)

    def test_own_attachment_resolves_server_side(self):
        self.assertEqual(resolve_attachments('jenya', [{'attachment_id': 'att-1'}], STORE), ['files/case-9301-invoice'])

    def test_other_users_attachment_is_unknown(self):
        with self.assertRaises(PermissionError) as cm:
            resolve_attachments('jenya', [{'attachment_id': 'att-2'}], STORE)
        self.assertEqual(str(cm.exception), 'unknown attachment')  # does not confirm the ID exists

    def test_error_does_not_echo_reference(self):
        try:
            resolve_attachments('jenya', [{'url': REFUSED[2]}], STORE)
        except PermissionError as e:
            self.assertNotIn('case-9302', str(e))


@unittest.skipUnless(importlib.util.find_spec('pydantic_ai'), 'install requirements-2.79.0.txt or -2.80.0.txt to run')
class InstalledLibraryTest(unittest.TestCase):
    def test_sanitize_messages_matches_recording(self):
        from importlib.metadata import version
        from sanitize_probe import URLS, survives
        fixed = tuple(int(x) for x in version('pydantic-ai-slim').split('.')[:2]) >= (2, 80)
        got = {label: survives(cls, url) for label, cls, url in URLS}
        self.assertEqual(got['public https document'], 'kept')
        self.assertEqual(got['gs:// URL'], 'dropped')
        provider_forms = ['Gemini Files API URL', 'Gemini Files API, upload host form', 'bare files/ name', 'Cloud Storage https URL']
        for label in provider_forms:
            self.assertEqual(got[label], 'dropped' if fixed else 'kept', label)


if __name__ == '__main__':
    unittest.main()
