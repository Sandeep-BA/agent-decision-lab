"""Which of two same-named cookies do Python servers read? Author: Sandeep Belgavi."""
from http.cookies import SimpleCookie
from importlib.metadata import version

HEADER = "sid=first; lang=en; sid=second"


def read_all(header: str = HEADER, name: str = "sid") -> dict[str, str]:
    from django.http.cookie import parse_cookie as django_parse
    from starlette.requests import cookie_parser
    from werkzeug.http import parse_cookie as werkzeug_parse

    many = werkzeug_parse(header)
    return {
        "http.cookies (standard library)": SimpleCookie(header)[name].value,
        f"Starlette {version('starlette')} request.cookies": cookie_parser(header)[name],
        f"Django {version('django')} request.COOKIES": django_parse(header)[name],
        f"Werkzeug {version('werkzeug')} request.cookies.get": many.get(name),
        f"Werkzeug {version('werkzeug')} request.cookies.getlist": str(many.getlist(name)),
    }


if __name__ == "__main__":
    print("Cookie:", HEADER)
    for k, v in read_all().items():
        print(f"  {k:42} {v}")
