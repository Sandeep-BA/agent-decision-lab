# duplicate_cookies

**Author: Sandeep Belgavi**

Companion to the guide *Two Cookies With the Same Name: Which One Your Server Reads* on aicassindra.com
(https://aicassindra.com/blogs/networking/duplicate_cookie_names_which_one_wins.html).

`cookies.mjs` models how a browser stores, matches and orders cookies, and refuses an ambiguous header with `readUnique`. `browser_check.mjs` replays six scenarios in Chrome and compares the Cookie header with the model. `parsers.py` and `npm_parser.mjs` show which of two values common server parsers return.

Files: cookies.mjs, browser_check.mjs, npm_parser.mjs, parsers.py, cookies.check.mjs, package.json, requirements.txt, expected_output.txt, .env.example.

## Prerequisites

Node.js 18 or newer for the model and the tests, without packages; recorded with Node.js 22.17.0 on Windows 11. The browser check needs playwright-core and an installed Chrome (recorded with Chrome 159). The parser table needs Python 3.12 or newer.

## Run

```
node cookies.mjs
node --test cookies.check.mjs
npm install
node browser_check.mjs
node npm_parser.mjs
python -m pip install -r requirements.txt
python parsers.py
```

## Expected output

```
two paths: stored, stored
  /               Cookie: lang=en | first wins en | last wins en
  /account/cases  Cookie: lang=kn; lang=en | first wins kn | last wins en
host first, then parent domain: stored, stored
  /               Cookie: sid=own; sid=planted | first wins own | last wins planted
  /account/cases  Cookie: sid=own; sid=planted | first wins own | last wins planted
parent domain first, then host: stored, stored
  /               Cookie: sid=planted; sid=own | first wins planted | last wins own
  /account/cases  Cookie: sid=planted; sid=own | first wins planted | last wins own
parent domain with a longer path: stored, stored
  /               Cookie: sid=own | first wins own | last wins own
  /account/cases  Cookie: sid=planted; sid=own | first wins planted | last wins own
delete without the Domain attribute: stored, nothing deleted
  /               Cookie: lang=en | first wins en | last wins en
  /account/cases  Cookie: lang=en | first wins en | last wins en
__Host- name: stored, rejected
  /               Cookie: __Host-sid=own | first wins own | last wins own
  /account/cases  Cookie: __Host-sid=own | first wins own | last wins own

Chrome 159.0.8154.108
same as model | two paths | / | lang=en
same as model | two paths | /account/cases | lang=kn; lang=en
same as model | host first, then parent domain | / | sid=own; sid=planted
same as model | host first, then parent domain | /account/cases | sid=own; sid=planted
same as model | parent domain first, then host | / | sid=planted; sid=own
same as model | parent domain first, then host | /account/cases | sid=planted; sid=own
same as model | parent domain with a longer path | / | sid=own
same as model | parent domain with a longer path | /account/cases | sid=planted; sid=own
same as model | delete without the Domain attribute | / | lang=en
same as model | delete without the Domain attribute | /account/cases | lang=en
same as model | __Host- name | / | __Host-sid=own
same as model | __Host- name | /account/cases | __Host-sid=own

cookie 2.0.2: first
cookie 0.7.2: first
Cookie: sid=first; lang=en; sid=second
  http.cookies (standard library)            second
  Starlette 1.11.2 request.cookies           second
  Django 6.1.4 request.COOKIES               second
  Werkzeug 3.1.9 request.cookies.get         first
  Werkzeug 3.1.9 request.cookies.getlist     ['first', 'second']
```

## Tests

Eight tests: path order, creation order, both reading rules picking the planted value in one scenario each, deletion with and without Domain, the `__Host-` prefix, `readUnique`, replacement and path matching. `browser_check.mjs` exits with 1 if Chrome and the model differ.

## Limitations

- The model covers host, path, order, deletion and the `__Host-` prefix, not expiry, SameSite, Partitioned or the public suffix list.
- Chrome only; other browsers were not measured.
- All values are placeholders and the hosts are *.localhost.
