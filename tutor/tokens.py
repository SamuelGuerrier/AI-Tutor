"""BPE demonstration. API usage, not this display, supplies billed token counts."""

from functools import lru_cache

import tiktoken


@lru_cache(maxsize=8)
def get_encoder(model: str):
    try:
        return tiktoken.encoding_for_model(model), True
    except KeyError:
        return tiktoken.get_encoding("o200k_base"), False


def inspect_tokens(text: str, model: str) -> dict:
    encoder, model_matched = get_encoder(model)
    ids = encoder.encode(text, disallowed_special=())
    rows = [{
        "Position": index + 1,
        "Token ID": token_id,
        "Token bytes": repr(encoder.decode_single_token_bytes(token_id)),
    } for index, token_id in enumerate(ids[:200])]
    return {
        "encoding": encoder.name,
        "model_matched": model_matched,
        "token_count": len(ids),
        "character_count": len(text),
        "rows": rows,
    }
