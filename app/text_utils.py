import re


TOKEN_PATTERN = r"[\w.\-\u4e00-\u9fff]"


def slugify(text):
    text = text.strip().lower()
    text = re.sub(r"\s+", "_", text)
    text = re.sub(r"[^\w\u4e00-\u9fff.-]+", "", text)
    return text or "item"


def split_list(value):
    return [x.strip() for x in re.split(r"[,，\n]", value) if x.strip()]


def common_prefix(values):
    if not values:
        return ""
    prefix = values[0]
    for value in values[1:]:
        while not value.startswith(prefix) and prefix:
            prefix = prefix[:-1]
    return prefix


def token_at_offset(text, offset):
    if offset < 0:
        return "", 0, 0
    left = offset
    while left > 0 and re.match(TOKEN_PATTERN, text[left - 1]):
        left -= 1
    right = offset
    while right < len(text) and re.match(TOKEN_PATTERN, text[right]):
        right += 1
    token = text[left:right].strip()
    return token, left, right
