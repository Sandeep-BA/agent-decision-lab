"""Which client-submitted file URLs survive pydantic_ai.messages.sanitize_messages?
Author: Sandeep Belgavi.

Builds one synthetic user message per URL form and runs the library's default
sanitization, as a UI adapter would for client history. No model or provider is called.
Run once per installed version (2.79.0 and 2.80.0 were recorded).

Usage: python sanitize_probe.py
"""
from importlib.metadata import version
from pydantic_ai.messages import ModelRequest, UserPromptPart, DocumentUrl, ImageUrl, sanitize_messages

URLS = [
    ('public https document', DocumentUrl, 'https://example.org/catalogue/returns-policy.pdf'),
    ('Gemini Files API URL', DocumentUrl, 'https://generativelanguage.googleapis.com/v1beta/files/case-9301-invoice'),
    ('Gemini Files API, upload host form', DocumentUrl, 'https://generativelanguage.googleapis.com/upload/v1beta/files/case-9301-invoice'),
    ('bare files/ name', DocumentUrl, 'files/case-9301-invoice'),
    ('Cloud Storage https URL', ImageUrl, 'https://storage.googleapis.com/belgavi-books-private/covers/9301.png'),
    ('gs:// URL', ImageUrl, 'gs://belgavi-books-private/covers/9301.png'),
]


def survives(cls, url):
    req = ModelRequest(parts=[UserPromptPart(content=['Summarise this for CASE-9301.', cls(url=url)])])
    try:
        out = sanitize_messages([req])
    except Exception as e:  # report, do not hide, a rejection raised as an error
        return f'error: {type(e).__name__}'
    kept = [c for m in out for p in m.parts if isinstance(p, UserPromptPart) for c in (p.content if isinstance(p.content, list) else []) if not isinstance(c, str)]
    return 'kept' if kept else 'dropped'


if __name__ == '__main__':
    print('pydantic-ai-slim', version('pydantic-ai-slim'))
    for label, cls, url in URLS:
        print(f'{label:36} {survives(cls, url)}')
