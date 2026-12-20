import abc
from typing import Any, override

import bencode2
from typing_extensions import final, get_origin, overload, override

from qbtools.func.binary_internal import *
from qbtools.func.debug import debug_object

# bencode2 返回的字典键是 bytes 类型，需要解码为 str
#
# 读取时，所有的key绝对都是utf-8。值可能存在不同编码的键，例如 "key.utf-8" 或 "key.utf_8"，它们代表同一个键
# 有这些的时候，值一定是字符串。如果没有这些，则数据不一定是什么编码。
#     -> 需要以utf-8尝试解码，不行就用输入的encoding，还不行再尝试 GBK、JIS
# 因此请求数据的时候必须明确要的是字符串还是字节数据
#     - 要求字符串，无法解码，就报错
#     - 要求字节数据，如果发现 utf-8 可解码的字符串，就报错，否则返回bytes
#
# 无论发生什么，回写时都改为使用原key不带后缀，且编码一律为 UTF-8


class base[T](abc.ABC):
    _encoding: str
    _debug_path: list[str]
    _data: T

    def __init__(self, parent: "base[Any] | None | str" = None):
        if isinstance(parent, base):
            self._encoding = parent._encoding
            self._debug_path = parent._debug_path.copy()
        elif isinstance(parent, str):
            self._encoding = ""
            self._debug_path = [parent]
        else:
            self._encoding = ""
            self._debug_path = []
        assert self._encoding != "utf-8"

    @override
    def __repr__(self) -> str:
        title = getattr(self, "title", None)
        if title is None:
            title = type(self).__name__ + ":" + self.path()
        return debug_object(self._data, title)

    def dump(self) -> str:
        return self.__repr__()

    def path(self) -> str:
        return "".join(self._debug_path)

    def int(self, key: str | int) -> int:
        try:
            value = self._data[key]
        except KeyError:
            value = 0
        if isinstance(value, int):
            return value
        raise TypeError(f"{key_name(key)} 的数据不是整数: {type(value).__name__}")

    def string(self, key: str | int, must_utf8: bool | None = False) -> str:
        try:
            value = self._data[key]
        except KeyError:
            value = ""
        if isinstance(value, bytes):
            if must_utf8:
                return value.decode("utf-8")
            return self._convert_string(value)
        else:
            raise TypeError(f"{key_name(key)} 的数据不是字符串: {type(value).__name__}")

    def bytes(self, key: str | int) -> bytes:
        try:
            value = self._data[key]
        except KeyError:
            value = b""
        if isinstance(value, bytes):
            return value
        raise TypeError(f"{key_name(key)} 的数据不是字节: {type(value).__name__}")

    def list(self, key: str | int) -> EncodedListReader:
        try:
            value = self._data[key]
        except KeyError:
            value = []
        if isinstance(value, list):
            r = EncodedListReader(value, self)
            r._debug_path.append(key_repr(key))
            return r
        raise TypeError(f"{key_name(key)} 的数据不是列表: {type(value).__name__}")

    def dict(self, key: str | int) -> EncodedDictReader:
        try:
            value = self._data[key]
        except KeyError:
            value = {}
        if isinstance(value, dict):
            r = EncodedDictReader(value, self)
            r._debug_path.append(key_repr(key))
            return r
        raise TypeError(f"{key_name(key)} 的数据不是字典: {type(value).__name__}")

    def raw_dict(self, key: str | int) -> dict[bytes, BencodeType]:
        try:
            value = self._data[key]
        except KeyError:
            value = {}
        if isinstance(value, dict):
            return value
        raise TypeError(f"{key_name(key)} 的数据不是字典: {type(value).__name__}")

    def raw_list(self, key: str | int) -> list[BencodeType]:
        try:
            value = self._data[key]
        except KeyError:
            value = []
        if isinstance(value, list):
            return value
        raise TypeError(f"{key_name(key)} 的数据不是列表: {type(value).__name__}")

    # 此函数用于实现未知编码（没有后缀）转换字符串逻辑
    def _convert_string(self, bytes: bytes) -> str:
        try_codecs = ["utf-8", "gbk", "jis", "latin-1"]
        if self._encoding:
            try_codecs.insert(0, self._encoding)
        for codec in try_codecs:
            try:
                return bytes.decode(codec)
            except:
                continue
        # 实际上 latin-1 应该总能解码，这个错误不可能发生
        raise ValueError(f"无法解码字节: {bytes}")

    def _all_keys[TK = str | int](self, key: TK) -> list[TK]:
        raise NotImplementedError("_all_keys 方法需要在子类中实现")

    def _before_write(self, key: str | int, value: Any) -> BencodeType:
        if type(value) is EncodedDictReader:
            value = value.raw()
        elif type(value) is EncodedListReader:
            value = value.raw()
        elif isinstance(value, str):
            value = value.encode("utf-8")
        else:
            validate_type(value, throw=True)

        new_type = type(value)
        for key in self._all_keys(key):
            old_type = type(self._data[key])
            if old_type is not new_type:
                raise TypeError(
                    f"类型不匹配: {key_name(key)} 原本为 {old_type.__name__}, 试图设置为 {new_type.__name__}"
                )

        return value


# BencodeType 定义了 bencode2 支持的类型，包括嵌套的列表和字典
type BencodeReader = bytes | int | EncodedListReader | EncodedDictReader
type BencodeType = bytes | int | list[BencodeType] | dict[bytes, BencodeType]
type BKeyType = bytes | str


def validate_type(value: Any, throw: bool = False) -> bool:
    if isinstance(value, (bytes, int, EncodedDictReader, EncodedListReader)):
        return True
    elif isinstance(value, list):
        return all(validate_type(v) for v in value)
    elif isinstance(value, dict):
        return all(isinstance(k, bytes) and validate_type(v) for k, v in value.items())
    else:
        if throw:
            raise TypeError(f"不支持的类型: {type(value).__name__}")
        return False


# EncodedDictReader 读取bencode2 返回的字典，处理编码转换
@final
class EncodedDictReader(base[dict[str, BencodeType]]):
    _restore_key: dict[str, str]

    def __init__(
        self,
        data: dict[bytes, BencodeType],
        parent: base[Any] | None | str = None,
    ):
        self._data, self._restore_key = to_dict(data)

        base.__init__(self, parent=parent)

    def raw(self) -> dict[bytes, BencodeType]:
        return {k.encode("utf-8"): v for k, v in self._data.items()}

    @override
    def string(self, key: str) -> str:
        return base.string(self, key, False)

    def update(self, key: str, value: Any) -> None:
        value = self._before_write(key, value)
        for k in self._all_keys(key):
            del self._data[k]
        self._data[key] = value

    @override
    def _all_keys(self, key: str) -> list[str]:
        r: list[str] = []
        for k in [key + ".utf-8", key + ".utf_8", key]:
            if k in self._data:
                r.append(k)
        return r

    def encode(self) -> bytes:
        data = {}
        for k, v in self._data.items():
            if k in self._restore_key:
                k = self._restore_key[k]
            data[k.encode("utf-8")] = v
        return bencode2.bencode(data)


# EncodedListReader 读取bencode2 返回的列表，处理编码转换
@final
class EncodedListReader[T = BencodeType](base[list[T]]):
    def __init__(self, data: list[BencodeType], parent: base[Any] | None | str = None):
        assert isinstance(data, list)
        self._data = data
        base.__init__(self, parent=parent)

    def raw(self) -> list[T]:
        return self._data

    def raw_typed[K](self, typ: type[K]) -> list[K]:
        from qbtools.func import binary_auto

        r = []
        for index, value in enumerate(self._data):
            if issubclass(typ, binary_auto.AutomanticDictReader):
                if not isinstance(value, dict):
                    raise TypeError(
                        f"使用 {typ.__name__} 读取时，列表元素必须是字典，实际类型为 {typ(value).__name__}"
                    )
                r.append(typ(EncodedDictReader(value, self)))
            else:
                # hint = get_origin(typ) or typ
                if typ is str:
                    r.append(self.string(index))
                elif typ is bytes:
                    r.append(self.bytes(index))
                elif typ is int:
                    r.append(self.int(index))
                else:
                    r.append(typ(value))
        return r

    @override
    def _all_keys(self, key: int) -> list[int]:
        return [key]

    @override
    def string(self, key: int) -> str:
        return base.string(self, key, False)


__all__ = ["BencodeReader", "BencodeType", "EncodedDictReader", "EncodedListReader"]
