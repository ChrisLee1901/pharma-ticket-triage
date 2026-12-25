"""Does a reply state a fact? Numbers are compared by value, everything else as text."""
import re
import unicodedata

UNITS = {"k": 1_000, "nghìn": 1_000, "ngàn": 1_000, "tr": 1_000_000, "triệu": 1_000_000}
NUMBER = re.compile(r"(\d{1,3}(?:[.,]\d{3})+(?!\d)|\d+(?:[.,]\d+)?)(?:\s*(k|nghìn|ngàn|triệu|tr)(?!\w))?")


def _number(match):
    digits, unit = match.groups()
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", digits):
        digits = re.sub("[.,]", "", digits)
    value = float(digits.replace(",", ".")) * UNITS.get(unit, 1)
    return f"{value:.0f}" if value == int(value) else f"{value:g}"


def normalize(text):
    text = unicodedata.normalize("NFC", text).lower()
    return NUMBER.sub(_number, re.sub(r"\s+", " ", text))


def contains(reply, group):
    """True when any accepted wording in the group appears as a whole phrase."""
    reply = normalize(reply)
    for wording in map(normalize, group):
        # A digit may be followed by a currency letter ("30000đ") but not by more digits
        end = r"(?!\d|[.,]\d)" if wording[-1].isdigit() else r"(?!\w)"
        if re.search(rf"(?<!\w)(?<!\d[.,]){re.escape(wording)}{end}", reply):
            return True
    return False
