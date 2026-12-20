from pprint import pprint
from typing import Any, get_origin, override

from typing_extensions import get_type_hints

import qbtools.func.binary
import qbtools.func.debug
from qbtools.func.binary import EncodedDictReader, EncodedListReader


class AutomanticDictReader:
    _object: EncodedDictReader
    _hints: dict[str, type]

    def __init__(self, object: EncodedDictReader):
        assert isinstance(object, EncodedDictReader)
        self._object = object
        self._hints = get_type_hints(type(self))

    def __getattr__(self, key: str):
        if key not in self._hints:
            raise AttributeError(
                f"{self._object.path()}{qbtools.func.binary.key_repr(key)} 不存在"
            )
        expected_type = self._hints[key]
        hint = get_origin(expected_type) or expected_type
        if issubclass(hint, EncodedListReader):
            value = self._object.list(key)
        elif issubclass(hint, EncodedDictReader):
            value = self._object.dict(key)
        elif issubclass(hint, str):
            value = self._object.string(key)
        elif issubclass(hint, bytes):
            value = self._object.bytes(key)
        elif issubclass(hint, int):
            value = self._object.int(key)
        elif issubclass(hint, list):
            value = self._object.raw_list(key)
        elif issubclass(hint, dict):
            value = self._object.raw_dict(key)
        else:
            if issubclass(hint, AutomanticDictReader):
                value = expected_type(self._object.dict(key))
            else:
                raise TypeError(f"类型标注错误: 不支持 {expected_type} 类型")
        return value

    @override
    def __setattr__(self, name: str, value: Any, /) -> None:
        if name.startswith("_"):
            super().__setattr__(name, value)
        else:
            self._object.update(name, value)

    def __repr__(self) -> str:
        return qbtools.func.debug.debug_object(self._object, type(self).__name__)

    def encode(self) -> bytes:
        return self._object.encode()


def MakeDictReader(dict: dict[bytes, Any], root: str, encoding: str):
    r = EncodedDictReader(dict, root)
    r._encoding = encoding
    return r
