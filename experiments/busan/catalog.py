"""Refresh public source metadata only. Never store raw responses or contact fields."""
import json
from urllib.request import urlopen

SOURCES = (("15069730", "fileData"), ("15025070", "fileData"), ("15157490", "openapi"))


def public_fields(item, expected):
    if str(item["identifier"]) != expected or item["isAccessibleForFree"] is not True:
        raise ValueError("source identity or free access changed")
    return dict(id=expected, title=item["name"], modified=item["dateModified"],
                license=item["license"]["name"], url=item["url"])


if __name__ == "__main__":
    for key, kind in SOURCES:
        with urlopen(f"https://www.data.go.kr/catalog/{key}/{kind}.json", timeout=20) as r:
            print(json.dumps(public_fields(json.load(r), key), ensure_ascii=False))
