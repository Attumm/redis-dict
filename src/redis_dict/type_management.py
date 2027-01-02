"""Type management module."""

import base64
from collections import OrderedDict, defaultdict
from contextvars import ContextVar
from datetime import date, datetime, time, timedelta
from decimal import Decimal
import json
import sys
from typing import Any, Callable, DefaultDict, Dict, FrozenSet, Iterator, List, Optional, Tuple
from uuid import UUID


SENTINEL = object()

EncodeFuncType = Callable[[Any], str]
DecodeFuncType = Callable[[str], Any]
EncodeType = Dict[str, EncodeFuncType]
DecodeType = Dict[str, DecodeFuncType]

_RAW_JSON_ENCODER = json.JSONEncoder()
_JSON_SCALARS: FrozenSet[type] = frozenset({str, int, float, bool, type(None)})
_JSON_SCALAR_NAMES: FrozenSet[str] = frozenset(t.__name__ for t in _JSON_SCALARS)
_JSON_SEQ_TYPES: FrozenSet[type] = frozenset({tuple, set, frozenset})
_ALL_CONTAINERS: FrozenSet[type] = frozenset({list, dict, tuple, set, frozenset, OrderedDict, defaultdict})
_BUILTIN_TYPES: Dict[str, type] = {
    t.__name__: t
    for t in (
        *_JSON_SCALARS,
        *_ALL_CONTAINERS,
        datetime,
        date,
        time,
        timedelta,
        Decimal,
        complex,
        bytes,
        UUID,
    )
}


class _TaggedValue(dict):  # type: ignore[type-arg]
    """Internal pre-prepared JSON type marker dict."""


def _create_default_encode(custom_encode_method: str) -> EncodeFuncType:
    def default_encode(obj: Any) -> str:
        return getattr(obj, custom_encode_method)()  # type: ignore[no-any-return]
    return default_encode


def _create_default_decode(cls: type, custom_decode_method: str) -> DecodeFuncType:
    def default_decode(encoded_str: str) -> Any:
        return getattr(cls, custom_decode_method)(encoded_str)
    return default_decode


def _wrap_typed_encode(class_type: type, encode: EncodeFuncType) -> EncodeFuncType:
    def typed_encode(obj: Any) -> str:
        return encode(obj)
    setattr(typed_encode, "_registered_type", class_type)
    return typed_encode


def _is_registered_type(value: Any, enc_reg: EncodeType, dec_reg: DecodeType) -> bool:
    obj_type = type(value)
    type_name = obj_type.__name__
    if type_name not in dec_reg and type_name not in enc_reg:
        return False
    expected = getattr(enc_reg.get(type_name), "_registered_type", None)
    enc_fn = enc_reg.get(type_name)
    dec_fn = dec_reg.get(type_name)
    if (
        expected is None
        and (enc_fn is None or enc_fn is _BUILTIN_ENCODERS.get(type_name))
        and (dec_fn is None or dec_fn is _BUILTIN_DECODERS.get(type_name))
    ):
        expected = _BUILTIN_TYPES.get(type_name)
    return expected is None or obj_type is expected


def _encode_unwrapped(obj: Any) -> str:
    prepared = RedisDictJSONEncoder()._prepare_in_context(obj)  # pylint: disable=protected-access
    return _RAW_JSON_ENCODER.encode(prepared["value"])


def _encode_defaultdict(obj: DefaultDict[Any, Any]) -> str:
    enc = RedisDictJSONEncoder()
    pairs = enc._prepare_in_context(obj)["value"]  # pylint: disable=protected-access
    is_plain = (
        "str" not in enc._encoding_reg  # pylint: disable=protected-access
        and "__type__" not in obj
        and all(type(k) is str for k in obj)  # pylint: disable=unidiomatic-typecheck
    )
    return _RAW_JSON_ENCODER.encode(dict(pairs) if is_plain else {"__type__": "dict", "value": pairs})


def encode_json(
    obj: Any,
    encoding_reg: Optional[EncodeType] = None,
    decoding_reg: Optional[DecodeType] = None,
) -> str:
    """Encode a Python object to a JSON string using the active or provided encoding registry.

    Args:
        obj (Any): The Python object to be encoded.
        encoding_reg (Optional[EncodeType]): Optional per-instance encoding registry.
        decoding_reg (Optional[DecodeType]): Optional per-instance decoding registry.

    Returns:
        str: The JSON-encoded string representation of the object.
    """
    return json.dumps(obj, cls=RedisDictJSONEncoder, encoding_reg=encoding_reg, decoding_reg=decoding_reg)


def decode_json(s: str, decoding_reg: Optional[DecodeType] = None) -> Any:
    """Decode a JSON string to a Python object using the active or provided decoding registry.

    Args:
        s (str): The JSON string to be decoded.
        decoding_reg (Optional[DecodeType]): Optional per-instance decoding registry.

    Returns:
        Any: The decoded Python object.
    """
    return json.loads(s, cls=RedisDictJSONDecoder, decoding_reg=decoding_reg)


decoding_registry: DecodeType = {
    type("").__name__: str,
    type(1).__name__: int,
    type(0.1).__name__: float,
    type(True).__name__: lambda x: x == "True",
    type(None).__name__: lambda x: None,
    "list": decode_json,
    "dict": decode_json,
    "tuple": lambda x: tuple(decode_json(x)),
    type(set()).__name__: lambda x: set(decode_json(x)),
    frozenset.__name__: lambda x: frozenset(decode_json(x)),
    OrderedDict.__name__: lambda x: OrderedDict(decode_json(x)),
    defaultdict.__name__: lambda x: defaultdict(type(None), decode_json(x)),
    datetime.__name__: datetime.fromisoformat,
    date.__name__: date.fromisoformat,
    time.__name__: time.fromisoformat,
    timedelta.__name__: lambda x: timedelta(seconds=float(x)),
    Decimal.__name__: Decimal,
    complex.__name__: lambda x: complex(*map(float, x.split(","))),
    bytes.__name__: base64.b64decode,
    UUID.__name__: UUID,
}

encoding_registry: EncodeType = {
    "list": encode_json,
    "dict": encode_json,
    "tuple": _encode_unwrapped,
    type(set()).__name__: _encode_unwrapped,
    frozenset.__name__: _encode_unwrapped,
    OrderedDict.__name__: _encode_unwrapped,
    defaultdict.__name__: _encode_defaultdict,
    datetime.__name__: datetime.isoformat,
    date.__name__: date.isoformat,
    time.__name__: time.isoformat,
    timedelta.__name__: lambda x: str(x.total_seconds()),
    complex.__name__: lambda x: f"{x.real},{x.imag}",
    bytes.__name__: lambda x: base64.b64encode(x).decode("ascii"),
}

_BUILTIN_ENCODERS: EncodeType = encoding_registry.copy()
_BUILTIN_DECODERS: DecodeType = decoding_registry.copy()
_DEFAULT_CONTAINER_ENCODERS: Dict[type, EncodeFuncType] = {
    t: encoding_registry[t.__name__] for t in _ALL_CONTAINERS
}

_active_registries: ContextVar[Tuple[EncodeType, DecodeType]] = ContextVar(
    "_active_registries", default=(encoding_registry, decoding_registry)
)

_json_container_decoders: Dict[str, Callable[[Any], Any]] = {
    "tuple": tuple,
    "set": set,
    "frozenset": frozenset,
    "dict": dict,
    "OrderedDict": OrderedDict,
    "defaultdict": lambda items: defaultdict(type(None), items),
}


def _encode_top_level(store_type: str, value: Any, enc_reg: EncodeType, dec_reg: DecodeType) -> Any:
    encoder = enc_reg.get(store_type)
    if encoder is None:
        return value
    token = _active_registries.set((enc_reg, dec_reg))
    try:
        return encoder(value)
    finally:
        _active_registries.reset(token)


def _decode_top_level(type_: str, value: str, enc_reg: EncodeType, dec_reg: DecodeType) -> Any:
    decoder = dec_reg.get(type_, _default_decoder)
    token = _active_registries.set((enc_reg, dec_reg))
    try:
        return decoder(value)
    finally:
        _active_registries.reset(token)


def _canonical_pair_key(pair: List[Any]) -> str:
    return json.dumps(pair[0], sort_keys=True, separators=(",", ":"))


def _plain_scalars_for(enc_reg: EncodeType) -> FrozenSet[type]:
    if _JSON_SCALAR_NAMES.isdisjoint(enc_reg):
        return _JSON_SCALARS
    return frozenset(t for t in _JSON_SCALARS if t.__name__ not in enc_reg)


def _default_containers_for(enc_reg: EncodeType) -> FrozenSet[type]:
    if all(enc_reg.get(t.__name__, fn) is fn for t, fn in _DEFAULT_CONTAINER_ENCODERS.items()):
        return _ALL_CONTAINERS
    return frozenset(t for t, fn in _DEFAULT_CONTAINER_ENCODERS.items() if enc_reg.get(t.__name__, fn) is fn)


def _enter_guard(obj: Any, seen: Optional[Dict[int, Any]], depth: List[int]) -> int:
    if seen is not None:
        oid = id(obj)
        if oid in seen:
            raise ValueError("Circular reference detected")
        seen[oid] = obj
        return oid
    if depth[0] >= depth[1]:
        raise RecursionError("maximum recursion depth exceeded while encoding a JSON object")
    depth[0] += 1
    return 0


def _exit_guard(
    oid: int,
    seen: Optional[Dict[int, Any]],
    depth: List[int],
    pairs: Optional[List[List[Any]]] = None,
) -> None:
    if seen is not None:
        seen.pop(oid, None)
    else:
        depth[0] -= 1
    if pairs is not None:
        pairs.sort(key=_canonical_pair_key)


def _mapping_entries(
    obj: Any,
    str_plain: bool,
    prep_key: Optional[Callable[[Any], Any]],
) -> Tuple[List[Tuple[Any, Any]], bool]:
    if prep_key is None:
        entries = list(obj.items())
        is_plain = str_plain and "__type__" not in obj and all(
            type(k) is str for k, _ in entries  # pylint: disable=unidiomatic-typecheck
        )
        return entries, is_plain
    kept: List[Tuple[Any, Any]] = []
    is_plain = str_plain and "__type__" not in obj
    for k, v in obj.items():
        if type(k) is str and str_plain:  # pylint: disable=unidiomatic-typecheck
            kept.append((k, v))
            continue
        try:
            kept.append((prep_key(k), v))
            is_plain = False
        except TypeError:
            continue
    return kept, is_plain


def _schedule_sequence(obj: Any, oid: int, work: List[Any]) -> Any:
    obj_type = type(obj)
    items = list(obj)
    arr: List[Any] = [None] * len(items)
    work.append((None, oid, None))
    for idx in range(len(items) - 1, -1, -1):
        work.append((arr, idx, items[idx]))
    return arr if obj_type is list else _TaggedValue({"__type__": obj_type.__name__, "value": arr})


def _try_decode_tagged_dict(obj: Dict[Any, Any], bound_dec: DecodeType) -> Tuple[Any, bool]:
    if len(obj) == 2 and "__type__" in obj and "value" in obj:
        type_name, value = obj["__type__"], obj["value"]
        if isinstance(type_name, str):
            if isinstance(value, (list, tuple)) and type_name in _json_container_decoders:
                return _json_container_decoders[type_name](value), True
            if type_name in bound_dec:
                return bound_dec[type_name](value), True
    return obj, False


class RedisDictJSONEncoder(json.JSONEncoder):
    """Extends JSON encoding capabilities by reusing RedisDict type conversion.

    Uses the active or provided decoding_registry and encoding_registry (falling back
    to str) to convert Python containers and extended types into JSON-compatible
    ``{"__type__": "TypeName", "value": <encoded value>}`` markers.
    """

    def __init__(
        self,
        *args: Any,
        encoding_reg: Optional[EncodeType] = None,
        decoding_reg: Optional[DecodeType] = None,
        **kwargs: Any,
    ) -> None:
        """Initialize the JSON encoder with optional per-instance type registries.

        Args:
            *args (Any): Positional arguments forwarded to json.JSONEncoder.
            encoding_reg (Optional[EncodeType]): Encoding registry override.
            decoding_reg (Optional[DecodeType]): Decoding registry override.
            **kwargs (Any): Keyword arguments forwarded to json.JSONEncoder.
        """
        super().__init__(*args, **kwargs)
        if encoding_reg is None and decoding_reg is None:
            self._encoding_reg, self._decoding_reg = _active_registries.get()
        else:
            self._encoding_reg = encoding_reg if encoding_reg is not None else {}
            self._decoding_reg = decoding_reg if decoding_reg is not None else {}

    def _schedule_container(
        self,
        obj: Any,
        oid: int,
        prep_key: Optional[Callable[[Any], Any]],
        work: List[Any],
    ) -> Any:
        obj_type = type(obj)
        if obj_type is list or obj_type in _JSON_SEQ_TYPES:
            return _schedule_sequence(obj, oid, work)
        entries, is_plain = _mapping_entries(obj, "str" not in self._encoding_reg, prep_key)
        if obj_type is dict and is_plain:
            out: Dict[str, Any] = {}
            work.append((None, oid, None))
            for k, v in reversed(entries):
                work.append((out, k, v))
            return out
        pairs: List[List[Any]] = [[k, None] for k, _ in entries]
        work.append((None, oid, pairs if (self.sort_keys and obj_type is not OrderedDict) else None))
        for idx in range(len(entries) - 1, -1, -1):
            work.append((pairs[idx], 1, entries[idx][1]))
            if prep_key is None:
                work.append((pairs[idx], 0, entries[idx][0]))
        return _TaggedValue({"__type__": obj_type.__name__, "value": pairs})

    def _prepare(
        self,
        root: Any,
        seen: Optional[Dict[int, Any]] = None,
        depth: Optional[List[int]] = None,
    ) -> Any:
        plain = _plain_scalars_for(self._encoding_reg)
        if type(root) in plain or type(root) is _TaggedValue:  # pylint: disable=unidiomatic-typecheck
            return root
        containers = _default_containers_for(self._encoding_reg)
        if seen is None and self.check_circular:
            seen = {}
        if depth is None:
            depth = [0, sys.getrecursionlimit()]
        prep_key = (lambda k: self._prepare(k, seen, depth)) if self.skipkeys else None
        box: List[Any] = [None]
        work: List[Any] = [(box, 0, root)]
        try:
            while work:
                target, slot, obj = work.pop()
                if target is None:
                    _exit_guard(slot, seen, depth, obj)
                    continue
                obj_type = type(obj)
                if obj_type in plain or obj_type is _TaggedValue:
                    target[slot] = obj
                    continue
                if obj_type in containers:
                    target[slot] = self._schedule_container(
                        obj, _enter_guard(obj, seen, depth), prep_key, work
                    )
                    continue
                res = self.default(obj)
                if type(res) in plain or type(res) is _TaggedValue:  # pylint: disable=unidiomatic-typecheck
                    target[slot] = res
                else:
                    work.append((None, _enter_guard(obj, seen, depth), None))
                    work.append((target, slot, res))
        finally:
            for target, slot, _ in work:
                if target is None:
                    _exit_guard(slot, seen, depth)
        return box[0]

    def default(self, o: Any) -> Any:
        """Overwrite default from json encoder.

        Args:
            o (Any): Object to be serialized.

        Raises:
            TypeError: If the object `o` cannot be serialized.

        Returns:
            Any: Serialized value.
        """
        type_name = type(o).__name__
        if _is_registered_type(o, self._encoding_reg, self._decoding_reg):
            return _TaggedValue({
                "__type__": type_name,
                "value": self._encoding_reg.get(type_name, _default_encoder)(o),
            })
        raise TypeError(f"Object of type {type_name} is not JSON serializable")

    def encode(self, o: Any) -> str:
        """Encode a Python object to a JSON string, preserving str-subclass extensions.

        Args:
            o (Any): Object to be serialized.

        Returns:
            str: JSON-encoded string.
        """
        if isinstance(o, str) and (
            type(o) is not str or "str" in self._encoding_reg  # pylint: disable=unidiomatic-typecheck
        ):
            return "".join(self.iterencode(o, _one_shot=True))
        return super().encode(o)

    def _prepare_in_context(self, o: Any) -> Any:
        token = _active_registries.set((self._encoding_reg, self._decoding_reg))
        try:
            return self._prepare(o)
        finally:
            _active_registries.reset(token)

    def iterencode(self, o: Any, _one_shot: bool = False) -> Iterator[str]:
        """Prepare nested containers and custom types before streaming JSON chunks.

        Args:
            o (Any): Object to be serialized.
            _one_shot (bool): Passed on to json.JSONEncoder.iterencode.

        Returns:
            Iterator[str]: The encoded JSON chunks.
        """
        return super().iterencode(self._prepare_in_context(o), _one_shot)


class RedisDictJSONDecoder(json.JSONDecoder):
    """JSON decoder leveraging RedisDict existing type conversion system."""

    def __init__(
        self,
        *args: Any,
        decoding_reg: Optional[DecodeType] = None,
        **kwargs: Any,
    ) -> None:
        """Overwrite the __init__ method from JSON decoder.

        Args:
            *args (Any): Positional arguments for initialization.
            decoding_reg (Optional[DecodeType]): Decoding registry override.
            **kwargs (Any): Keyword arguments for initialization.
        """
        active_enc, active_dec = _active_registries.get()
        self._encoding_reg = active_enc
        self._decoding_reg = decoding_reg if decoding_reg is not None else active_dec
        bound_dec = self._decoding_reg
        user_obj_hook = kwargs.pop("object_hook", None)
        user_pairs_hook = kwargs.pop("object_pairs_hook", None)

        if user_pairs_hook is not None:
            def _pairs_hook(pairs: List[Tuple[str, Any]]) -> Any:
                if len(pairs) == 2:
                    decoded, matched = _try_decode_tagged_dict(dict(pairs), bound_dec)
                    if matched:
                        return decoded
                return user_pairs_hook(pairs)
            kwargs["object_pairs_hook"] = _pairs_hook
        else:
            def _obj_hook(obj: Dict[Any, Any]) -> Any:
                decoded, matched = _try_decode_tagged_dict(obj, bound_dec)
                if matched:
                    return decoded
                return user_obj_hook(obj) if user_obj_hook is not None else obj
            kwargs["object_hook"] = _obj_hook
        super().__init__(*args, **kwargs)

    def raw_decode(self, s: str, idx: int = 0) -> Tuple[Any, int]:
        """Decode a JSON document from ``s`` with active per-instance decoding context.

        Args:
            s (str): JSON string to decode.
            idx (int): Starting index within ``s``.

        Returns:
            Tuple[Any, int]: Decoded Python object and end index.
        """
        token = _active_registries.set((self._encoding_reg, self._decoding_reg))
        try:
            return super().raw_decode(s, idx)
        finally:
            _active_registries.reset(token)


def _default_decoder(x: str) -> str:
    """Pass-through decoder that returns the input string unchanged.

    Args:
        x (str): The input string.

    Returns:
        str: The same input string.
    """
    return x


def _default_encoder(x: Any) -> str:
    """Return the string representation of ``x``.

    Args:
        x (Any): The input object.

    Returns:
        str: String representation of the object.
    """
    return str(x)
