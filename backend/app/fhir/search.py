"""組 FHIR 搜尋參數的工具"""


def token(system: str, value: str) -> str:
    """組出 system|value 格式的 token 搜尋值"""
    # `,` `|` `$` `\` 跳脫這些字元，避免觸發在搜尋值時的特殊意義，讓其變一般文字
    for char in ("\\", ",", "|", "$"):
        value = value.replace(char, "\\" + char)
    return f"{system}|{value}"
