"""Embedding recipe stored with every vector. Author: Sandeep Belgavi."""
EMBED_RECIPE = {
    "model": "nomic-embed-text",
    "model_digest": "0a109f422b47",
    "document_prefix": "search_document: ",
    "query_prefix": "search_query: ",
    "max_input_tokens": 2048,
    "normalised": False,
}


def embed_document(text, embed, recipe=EMBED_RECIPE):
    return {"vector": embed(recipe["document_prefix"] + text), "recipe": dict(recipe)}


def embed_query(text, embed, index_recipe, recipe=EMBED_RECIPE):
    if index_recipe != recipe:
        raise RuntimeError("query recipe does not match the index recipe")
    return embed(recipe["query_prefix"] + text)
