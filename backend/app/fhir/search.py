"""組 FHIR 搜尋參數的工具"""


def token(system: str, value: str) -> str:
    """組出 system|value 格式的 token 搜尋值"""
    # `,` `|` `$` `\` 在搜尋值裡有特殊意義，例如逗號代表「或」，要跳脫
    for char in ("\\", ",", "|", "$"):
        value = value.replace(char, "\\" + char)
    return f"{system}|{value}"
