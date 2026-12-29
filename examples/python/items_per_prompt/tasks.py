"""Messages, labels and prompts for the items-per-prompt companion. Author: Sandeep Belgavi."""
import random
import re

LABELS = ("damaged", "late", "wrong_item", "address", "praise")
MEANING = "damaged: the item arrived broken or stained. late: the item has not arrived in time. wrong_item: another item arrived. address: the delivery address must be changed. praise: thanks, nothing to do."

# (text, correct label); synthetic messages to Belgavi's Book Store.
MESSAGES = [
    ("The atlas came with a torn cover.", "damaged"),
    ("My parcel was due on Monday and it is Thursday now.", "late"),
    ("I ordered a cookbook and got a crime novel.", "wrong_item"),
    ("Please send the parcel to my new flat instead.", "address"),
    ("Lovely wrapping, thank you so much!", "praise"),
    ("Half of the pages are stained with water.", "damaged"),
    ("Where is my order? It should have been here last week.", "late"),
    ("This is volume two, but I asked for volume one.", "wrong_item"),
    ("I moved. Can you update where it is delivered?", "address"),
    ("The best book store in town. Great service.", "praise"),
    ("The spine is broken and pages fall out.", "damaged"),
    ("Still waiting for the poetry book after three weeks.", "late"),
    ("You sent the German edition, not the English one.", "wrong_item"),
    ("The house number on my order is wrong, it is 14.", "address"),
    ("My daughter loves the picture book. Thanks!", "praise"),
    ("The box was crushed and the globe has a dent.", "damaged"),
]
# Messages that fit two labels; used to see how far the neighbours pull the answer.
UNCLEAR = [
    "The parcel is not what I expected.",
    "I have a problem with my last order.",
    "The delivery did not go well.",
    "Please look at my order again.",
]
HEAD = f"You label messages sent to a book store. Labels: {MEANING}\n"


def single_prompt(text):
    return HEAD + f"Message: {text}\nAnswer with one label and nothing else."


def batch_prompt(texts):
    lines = "\n".join(f"{i}. {t}" for i, t in enumerate(texts, 1))
    return HEAD + f"Messages:\n{lines}\nAnswer with one line per message in the form number: label, for example 1: late. Write nothing else."


def parse_single(answer):
    found = [x for x in LABELS if re.search(rf"\b{x}\b", answer.lower().replace(" item", "_item"))]
    return found[0] if len(found) == 1 else None


def parse_batch(answer, n):
    """Label per number; None if a number is missing, repeated with another label, or has no single valid label."""
    out = {}
    for line in answer.splitlines():
        m = re.match(r"\W*(\d+)\W+(.*)", line.strip())
        if m and 1 <= int(m[1]) <= n:
            out.setdefault(int(m[1]), set()).add(parse_single(m[2]))
    return [next(iter(out[i])) if len(out.get(i, ())) == 1 else None for i in range(1, n + 1)]


def orders(count=5):
    """The given order and further shuffles of the message numbers."""
    base = list(range(len(MESSAGES)))
    out = [base]
    for seed in range(1, count):
        o = base[:]
        random.Random(seed).shuffle(o)
        out.append(o)
    return out
