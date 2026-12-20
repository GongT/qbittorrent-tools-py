from typing_extensions import Any

MAX_LIST_ELEMENT = 5


def _sorted_dict(d: dict[str, Any]) -> list[tuple[str, Any]]:
    return sorted(d.items(), key=lambda item: item[0])

def type_part(key: str, value: Any, must_details: list[str] = []) -> str:
    r = ""
    if type(value) is dict:
        if value:
            r = f"{color(f"dict[{len(value)}]",'38;5;5')}{color('(', '2')}"
            idx = 0
            for k, v in _sorted_dict(value):
                if idx >= MAX_LIST_ELEMENT and k not in must_details:
                    break
                k = str(k)
                idx += 1
                ch = type_part(key + "." + k, v, must_details).replace("\n", "\n  ")
                r += f"\n    {k}: {ch}"
            r += color(f"\n  ) * {len(value)} keys", "2")
        else:
            r = color(f"empty dict", "2")
    elif type(value) is list:
        if value:
            t = type(value[0]).__name__
            r = f"{color(t, '38;5;5')}{color(f'[', '2')}{color(str(len(value)), '38;5;11')}{color(f'](', '2')}"
            for i, v in enumerate(value):
                if i >= MAX_LIST_ELEMENT and key not in must_details:
                    break
                ch = type_part(key + f"[{i}]", v, must_details).replace("\n", "\n  ")
                r += f"\n    {color(f'[{i}]', '2')}: {ch}"
            r += color(f"\n  ) * {len(value)} items", "2")
        else:
            r = color(f"empty list", "2")
    elif isinstance(value, (str, bytes)):
        r += limit_size(value, 60, "38;5;2", '"')
    elif isinstance(value, (int, float, bool)):
        r += color(str(value), "38;5;11")
    else:
        r += repr(value).replace("\n", "\n  ")
    return r


def debug_object(obj: Any, name: str = "", must_details: list[str] = []) -> str:
    if hasattr(obj, "dump"):
        return obj.dump().replace("\n", "\n  ")

    if not name:
        name = type(obj).__name__

    def dump_dict(d: dict[str, Any]) -> str:
        r = ""
        for k, v in _sorted_dict(d):
            if k.startswith("_"):
                continue
            r += f"  {color(k, '2;38;5;2')}: {type_part(k ,v, must_details)}\n"
        return r.rstrip("\n")

    r = f"{color(name,'38;5;5')}{color('(', '2')}\n"
    if isinstance(obj, dict):
        r += dump_dict(obj)
    else:
        raise TypeError(f"类型 {type(obj).__name__} 需要定义 dump 方法")
    r += color(f"\n) <-- {name}", "2")
    return r


def color(text: str, code: str) -> str:
    return f"\x1b[{code}m{text}\x1b[0m" if code else text


def limit_size(
    input: str | bytes, max_len: int = 50, color_code: str = "", surround: str = ""
) -> str:
    s = str(input)
    note = f"... ({len(input)} bytes)"
    if len(s) <= max_len + len(note):
        return color(f"{surround}{s}{surround}", color_code)

    r = color(f"{surround}{s[:max_len]}", color_code)
    r += color(note, "2")

    if surround:
        r += color(f"{surround}", color_code)

    return r
