from typing import Any


def to_dict(d: dict[bytes, Any]):
    r: dict[str, Any] = {}
    rename: dict[str, str] = {}
    for k, v in d.items():
        ok = must_utf8(k)
        k = ok.replace("-", "_").replace(" ", "_")
        if k != ok:
            rename[k] = ok
        r[k] = v
    return r, rename


def must_utf8(b: bytes) -> str:
    try:
        return b.decode("utf-8")
    except Exception:
        raise ValueError(
            f"\x1b[38;5;11m无法以 UTF-8 解码: [{type(b).__name__}] {str(b)}\x1b[0m"
        )


def maybe_utf8(b: Any) -> str | Any:
    if not isinstance(b, bytes):
        return b
    try:
        return b.decode("utf-8")
    except:
        return b


def try_decode(b: bytes, error: str = "") -> str:
    try:
        return b.decode("utf-8")
    except:
        print(
            f"\x1b[38;5;11m无法以 UTF-8 解码 {error}: {str(b)}\x1b[0m", file=sys.stderr
        )
        # traceback.print_stack()
        return str(b)


def key_name(key: str | int) -> str:
    return f"数组下标 {key}" if isinstance(key, int) else f"对象元素 {key}"


def key_repr(key: str | int) -> str:
    return f"[{key}]" if isinstance(key, int) else f".{key}"
