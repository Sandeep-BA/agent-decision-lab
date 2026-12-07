"""Three synthetic intake messages for Belgavi's Book Store. Author: Sandeep Belgavi."""

ACCOUNTS = {"geetha@example.com": "ACC-1001", "chat-visitor-7731": "ACC-1002", "dinky@example.com": "ACC-1003"}

EMAIL = """From: Geetha <geetha@example.com>
To: help@books.example
Subject: Re: Damaged copy
Date: Mon, 07 Dec 2026 09:40:00 +0530
Message-ID: <reply-5512@example.com>
Content-Type: text/plain

The cover of my copy of order ORD-55102 is torn. Can you send a new one?

On Mon, 16 Nov 2026, Belgavi's Book Store wrote:
> Thank you for your order ORD-41877.
> It has been dispatched.

--
Geetha
"""

CHAT = {"session_id": "chat-20261207-0042", "visitor": "chat-visitor-7731", "vip": True, "turns": [
    {"role": "agent", "text": "Hello, how can I help?", "at": "2026-12-07T04:10:00+00:00"},
    {"role": "customer", "text": "hi", "at": "2026-12-07T04:10:05+00:00"},
    {"role": "customer", "text": "my order hasn't arrived", "at": "2026-12-07T04:10:20+00:00"},
    {"role": "customer", "text": "it's ORD-55190 or maybe ORD-55191, I ordered twice", "at": "2026-12-07T04:10:41+00:00"},
]}

FORM = {"submission_id": "form-88213", "email": "Dinky@example.com", "order_number": "55223",
        "request_type": "return", "message": "I would like to return a book that arrived twice.",
        "submitted_at": "2026-12-07T11:02:00+05:30"}

MESSAGES = [("CASE-9204", "smtp", "text/plain", EMAIL), ("CASE-9205", "chat-webhook", "application/json", CHAT),
            ("CASE-9206", "form-endpoint", "application/json", FORM)]
