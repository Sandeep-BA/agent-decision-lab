"""Run the CASE-4107 fixture names through the builder. Author: Sandeep Belgavi."""
import json
from cd_header import content_disposition

NAMES = [
    "CASE-4107-return.pdf",
    "Géetha return.pdf",
    "invoice.pdf.exe",
    "../../etc/report.pdf",
    "CON.txt",
    ".bashrc",
    "report.pdf. ",
    'Jenya"s list.pdf',
    "report.pdf\r\nSet-Cookie: session=forged",
]


def run():
    out = []
    for name in NAMES:
        try:
            out.append({"name": name, "header": content_disposition(name)})
        except ValueError as e:
            out.append({"name": name, "rejected": str(e)})
    return out


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=1))
