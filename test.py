from collections import defaultdict


def numberOfSpecialChars(word: str) -> int:

    hash_map = {}

    for c in word:
        if c.lower() in hash_map and hash_map[c.lower()] == -1:
            continue
        if c == c.lower():
            if c not in hash_map:
                hash_map[c] = 0
            else:
                if hash_map[c] == 1:
                    hash_map[c] = -1
        else:
            if c.lower() not in hash_map:
                hash_map[c.lower()] = -1
            else:
                if hash_map[c.lower()] == 0:
                    hash_map[c.lower()] = 1
    res = 0
    for key in hash_map:
        if hash_map[key] == 1:
            res += 1

    return 0


word = "AbBCab"
numberOfSpecialChars(word)
