"""Which tokens of a document end up inside an embedded span. Author: Sandeep Belgavi."""


def spans(doc_tokens, chunk, overlap, limit, prefix, special, mode="truncate"):
    usable = limit - special - prefix
    if usable <= 0 or overlap >= chunk:
        raise ValueError("invalid chunking settings")
    out, start = [], 0
    while start < doc_tokens:
        end = min(start + chunk, doc_tokens)
        if end - start <= usable:
            out.append((start, end, "fits", (start, end)))
        elif mode == "truncate":
            out.append((start, end, "truncated", (start, start + usable)))
        else:
            out.append((start, end, "rejected", None))
        if end == doc_tokens:
            break
        start += chunk - overlap
    return usable, out


def uncovered(doc_tokens, chunk_spans):
    covered = [False] * doc_tokens
    for _, _, _, span in chunk_spans:
        if span:
            for i in range(*span):
                covered[i] = True
    return covered.count(False), covered
