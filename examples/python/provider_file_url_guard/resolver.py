"""Resolve client attachments to provider references without trusting client strings.
Author: Sandeep Belgavi. This is the resolver shown in the guide.

Clients send either a public https URL the model may fetch, or an opaque attachment ID
issued by the application. Provider references (Gemini Files API names and URLs, Cloud
Storage URLs, anything without https) are never accepted from clients.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Attachment:
    attachment_id: str
    owner: str
    provider_ref: str  # e.g. a provider file name; never sent to or accepted from clients


PROVIDER_PREFIXES = ('https://generativelanguage.googleapis.com/', 'https://storage.googleapis.com/')


def resolve_attachments(user: str, client_parts: list[dict], store: dict[str, Attachment]) -> list[str]:
    """Turn client attachment IDs into provider references, refusing anything else."""
    refs = []
    for part in client_parts:
        if 'url' in part:
            url = part['url']
            if not url.startswith('https://') or url.startswith(PROVIDER_PREFIXES):
                raise PermissionError('only public https URLs are accepted from clients')
            refs.append(url)  # an ordinary public URL the model may fetch
        elif 'attachment_id' in part:
            att = store.get(part['attachment_id'])
            if att is None or att.owner != user:
                raise PermissionError('unknown attachment')
            refs.append(att.provider_ref)
    return refs
