"""Keyword memory search and combining marks: three tokenizers on synthetic help-desk notes.

Author: Sandeep Belgavi. Original teaching example for aicassindra.com.

Hindi, Kannada and many other scripts write vowel signs and the virama as combining marks
(Unicode categories Mn and Mc). Python's `\\w` does not match them, so `re.findall(r"\\w+")` cuts
one word into fragments, and a keyword search that compares word sets then matches notes that share
only a fragment. This module compares:

* `regex_w`   - re.findall(r"\\w+") after NFC, the common default,
* `with_marks` - letters, digits, underscore and the marks that follow them,
* `exact`     - with_marks plus whole-word comparison only (no fragments exist to share).

Standard library only. No model or network is used.
"""
import re
import unicodedata

NOTES = {
    "CASE-8101": "Geetha asked for a किताब return; the cover was torn.",
    "CASE-8102": "Jenya wants a वापसी (refund) for a late parcel.",
    "CASE-8103": "Tanishka ordered a ಕನ್ನಡ dictionary and a ಪುಸ್ತಕ of poems.",
    "CASE-8104": "Dinky wrote नमस्ते and asked about the तकिया cover in the gift set.",
    "CASE-8105": "Hansini sent the ọ̀rọ̀ word list for the Yoruba primer.",
    "CASE-8106": "Geetha confirmed the café voucher and the ತಕರಾರು about delivery.",
}

QUERIES = ["किताब", "वापसी", "ಕನ್ನಡ", "ಪುಸ್ತಕ", "नमस्ते", "ọ̀rọ̀", "café", "cafe\u0301"]


def regex_w(text):
    return {w.lower() for w in re.findall(r"\w+", unicodedata.normalize("NFC", text))}


def _is_mark(c):
    return unicodedata.category(c)[0] == "M"


def _is_word(c):
    return c.isalnum() or c == "_" or _is_mark(c)


def with_marks(text):
    words, cur = set(), ""
    for c in unicodedata.normalize("NFC", text) + " ":
        if _is_word(c) and (cur or not _is_mark(c)):  # a mark with no letter before it starts nothing
            cur += c
        else:
            if cur:
                words.add(cur.lower())
            cur = ""
    return words


TOKENIZERS = {"regex_w": regex_w, "with_marks": with_marks}


def search(tokenizer, query, notes=NOTES):
    q = tokenizer(query)
    return sorted(case for case, text in notes.items() if q & tokenizer(text))


# Hand-labelled ground truth: the notes that contain the query as a whole word.
EXPECTED = {"किताब": ["CASE-8101"], "वापसी": ["CASE-8102"], "ಕನ್ನಡ": ["CASE-8103"], "ಪುಸ್ತಕ": ["CASE-8103"],
            "नमस्ते": ["CASE-8104"], "ọ̀rọ̀": ["CASE-8105"], "café": ["CASE-8106"], "cafe\u0301": ["CASE-8106"]}


def expected(query):
    return EXPECTED[query]


def table():
    rows = []
    for q in QUERIES:
        truth = expected(q)
        row = {"query": q, "expected": truth}
        for name, tok in TOKENIZERS.items():
            got = search(tok, q)
            row[name] = got
            row[name + "_wrong"] = len(set(got) - set(truth)) + len(set(truth) - set(got))
        rows.append(row)
    return rows


def main():
    print("query      tokens with \\w+        expected      regex_w                   with_marks")
    for r in table():
        frags = sorted(regex_w(r["query"]))
        print(f"{r['query']:<10} {str(frags):<22} {','.join(c[-4:] for c in r['expected']):<13} "
              f"{','.join(c[-4:] for c in r['regex_w']):<25} {','.join(c[-4:] for c in r['with_marks'])}")
    total = {n: sum(r[n + "_wrong"] for r in table()) for n in TOKENIZERS}
    print("wrong results over all queries:", total)


if __name__ == "__main__":
    main()
