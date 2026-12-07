"""Recorded search variants, selected only when a fresh child process starts."""
from runtime import ROOT
import json


def settings(role, seed, seconds, depth, beam):
    result = dict(seconds=seconds, depth=depth, beam=beam, ingress_guided=True,
                  policy='original_guided_search')
    path = ROOT / 'continuation' / 'deeper_search_policy.json'
    if not path.is_file():
        return result
    policy = json.loads(path.read_text(encoding='utf-8'))
    if policy.get('version') != 1:
        raise ValueError('Unsupported search policy')
    variants = policy[role]
    index = (seed // (17 if role == 'main' else 19)) % len(variants)
    chosen = variants[index]
    if not (1 <= chosen['depth'] <= 10 and 1 <= chosen['beam'] <= 20
            and 60 <= chosen['seconds'] <= 1800
            and isinstance(chosen['ingress_guided'], bool)):
        raise ValueError('Search parameters outside recorded experiment bounds')
    return dict(chosen, policy=policy['name'], variant=index)
