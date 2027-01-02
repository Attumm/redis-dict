import sys
import json
import unittest

from typing import Any

from collections import Counter, ChainMap
from dataclasses import dataclass
from ipaddress import IPv4Address, IPv6Address
from pathlib import Path
from queue import Queue, PriorityQueue
from typing import NamedTuple
from enum import Enum

from datetime import datetime, date, time, timedelta
from decimal import Decimal
from collections import OrderedDict, defaultdict
from uuid import UUID

sys.path.append(str(Path(__file__).parent.parent.parent / "src"))
from redis_dict.type_management import  encode_json, decode_json, RedisDictJSONEncoder, RedisDictJSONDecoder


class TestJsonEncoding(unittest.TestCase):
    def setUp(self):

        # Below are tests that contain types that handled by default json encoding/decoding
        self.skip_assert_raise_type_error_test = {
            "str", "int", "float", "dict", "list",
            "NoneType", "defaultdict", "OrderedDict",
            "bool", "str,int,bool in list", "None,float,list in list",
            "str,dict,set in list", "tuple",
        }

    def _assert_value_encodes_decodes(self, value: Any) -> None:
        """Helper method to assert a value can be encoded and decoded correctly"""
        encoded = json.dumps(value, cls=RedisDictJSONEncoder)
        result = json.loads(encoded, cls=RedisDictJSONDecoder)
        self.assertEqual(value, result)

    def test_happy_path(self):
        test_cases = [
            ("Hello World", "str"),
            (42, "int"),
            (3.14, "float"),
            (True, "bool"),
            (None, "NoneType"),

            ([1, 2, 3], "list"),
            ({"a": 1, "b": 2}, "dict"),
            ((1, 2, 3), "tuple"),
            ({1, 2, 3}, "set"),

            (datetime(2024, 1, 1, 12, 30, 45), "datetime"),
            (date(2024, 1, 1), "date"),
            (time(12, 30, 45), "time"),
            (timedelta(days=1, hours=2), "timedelta"),

            (Decimal("3.14159"), "Decimal"),
            (complex(1, 2), "complex"),
            (bytes([72, 101, 108, 108, 111]), "bytes"),
            (UUID('12345678-1234-5678-1234-567812345678'), "UUID"),

            (OrderedDict([('a', 1), ('b', 2)]), "OrderedDict"),
            (defaultdict(type(None), {'a': 1, 'b': 2}), "defaultdict"),
            (frozenset([1, 2, 3]), "frozenset"),
        ]

        for test_case_input, test_case_title in test_cases:
            with self.subTest(f"Testing happy mixed list path: {test_case_title}"):
                self._assert_value_encodes_decodes(test_case_input)

                if test_case_title not in self.skip_assert_raise_type_error_test:
                    with self.assertRaises(TypeError):
                        json.loads(json.dumps(test_case_input))

    def test_empty_path(self):
        test_cases = [
            ("", "str"),
            (0, "int"),
            (0.0, "float"),
            (False, "bool"),
            (None, "NoneType"),

            ([], "list"),
            ({}, "dict"),
            ((), "tuple"),
            (set(), "set"),

            (datetime.min, "datetime"),
            (date.min, "date"),
            (time.min, "time"),
            (timedelta(), "timedelta"),

            (Decimal("0"), "Decimal"),
            (complex(0, 0), "complex"),
            (bytes(), "bytes"),
            (UUID('00000000-0000-0000-0000-000000000000'), "UUID"),

            (OrderedDict(), "OrderedDict"),
            (defaultdict(type(None)), "defaultdict"),
            (frozenset(), "frozenset"),
        ]

        for test_case_input, test_case_title in test_cases:
            with self.subTest(f"Testing happy mixed list path: {test_case_title}"):
                self._assert_value_encodes_decodes(test_case_input)

                if test_case_title not in self.skip_assert_raise_type_error_test:
                    with self.assertRaises(TypeError):
                        json.loads(json.dumps(test_case_input))

    def test_happy_nested_dict(self):
        test_cases = [
            ({"value": "Hello World"}, "str"),
            ({"value": 42}, "int"),
            ({"value": 3.14}, "float"),
            ({"value": True}, "bool"),
            ({"value": None}, "NoneType"),

            ({"value": [1, 2, 3]}, "list"),
            ({"value": {"a": 1, "b": 2}}, "dict"),
            ({"value": (1, 2, 3)}, "tuple"),
            ({"value": {1, 2, 3}}, "set"),

            ({"value": datetime(2024, 1, 1, 12, 30, 45)}, "datetime"),
            ({"value": date(2024, 1, 1)}, "date"),
            ({"value": time(12, 30, 45)}, "time"),
            ({"value": timedelta(days=1, hours=2)}, "timedelta"),

            ({"value": Decimal("3.14159")}, "Decimal"),
            ({"value": complex(1, 2)}, "complex"),
            ({"value": bytes([72, 101, 108, 108, 111])}, "bytes"),
            ({"value": UUID('12345678-1234-5678-1234-567812345678')}, "UUID"),

            ({"value": OrderedDict([('a', 1), ('b', 2)])}, "OrderedDict"),
            ({"value": defaultdict(type(None), {'a': 1, 'b': 2})}, "defaultdict"),
            ({"value": frozenset([1, 2, 3])}, "frozenset"),
        ]

        for test_case_input, test_case_title in test_cases:
            with self.subTest(f"Testing happy mixed list path: {test_case_title}"):
                self._assert_value_encodes_decodes(test_case_input)

                if test_case_title not in self.skip_assert_raise_type_error_test:
                    with self.assertRaises(TypeError):
                        json.loads(json.dumps(test_case_input))

    def test_happy_nested_dict_two_levels(self):
        test_cases = [
            ({"level1": {"value": "Hello World"}}, "str"),
            ({"level1": {"value": 42}}, "int"),
            ({"level1": {"value": 3.14}}, "float"),
            ({"level1": {"value": True}}, "bool"),
            ({"level1": {"value": None}}, "NoneType"),

            ({"level1": {"value": [1, 2, 3]}}, "list"),
            ({"level1": {"value": {"a": 1, "b": 2}}}, "dict"),
            ({"level1": {"value": (1, 2, 3)}}, "tuple"),
            ({"level1": {"value": {1, 2, 3}}}, "set"),

            ({"level1": {"value": datetime(2024, 1, 1, 12, 30, 45)}}, "datetime"),
            ({"level1": {"value": date(2024, 1, 1)}}, "date"),
            ({"level1": {"value": time(12, 30, 45)}}, "time"),
            ({"level1": {"value": timedelta(days=1, hours=2)}}, "timedelta"),

            ({"level1": {"value": Decimal("3.14159")}}, "Decimal"),
            ({"level1": {"value": complex(1, 2)}}, "complex"),
            ({"level1": {"value": bytes([72, 101, 108, 108, 111])}}, "bytes"),
            ({"level1": {"value": UUID('12345678-1234-5678-1234-567812345678')}}, "UUID"),

            ({"level1": {"value": OrderedDict([('a', 1), ('b', 2)])}}, "OrderedDict"),
            ({"level1": {"value": defaultdict(type(None), {'a': 1, 'b': 2})}}, "defaultdict"),
            ({"level1": {"value": frozenset([1, 2, 3])}}, "frozenset"),
        ]

        for test_case_input, test_case_title in test_cases:
            with self.subTest(f"Testing happy mixed list path: {test_case_title}"):
                self._assert_value_encodes_decodes(test_case_input)

                if test_case_title not in self.skip_assert_raise_type_error_test:
                    with self.assertRaises(TypeError):
                        json.loads(json.dumps(test_case_input))

    def test_happy_list(self):
        test_cases = [
            (["Hello World"], "str"),
            ([42], "int"),
            ([3.14], "float"),
            ([True], "bool"),
            ([None], "NoneType"),

            ([[1, 2, 3]], "list"),
            ([{"a": 1, "b": 2}], "dict"),
            ([(1, 2, 3)], "tuple"),
            ([{1, 2, 3}], "set"),

            ([datetime(2024, 1, 1, 12, 30, 45)], "datetime"),
            ([date(2024, 1, 1)], "date"),
            ([time(12, 30, 45)], "time"),
            ([timedelta(days=1, hours=2)], "timedelta"),

            ([Decimal("3.14159")], "Decimal"),
            ([complex(1, 2)], "complex"),
            ([bytes([72, 101, 108, 108, 111])], "bytes"),
            ([UUID('12345678-1234-5678-1234-567812345678')], "UUID"),

            ([OrderedDict([('a', 1), ('b', 2)])], "OrderedDict"),
            ([defaultdict(type(None), {'a': 1, 'b': 2})], "defaultdict"),
            ([frozenset([1, 2, 3])], "frozenset"),
        ]

        for test_case_input, test_case_title in test_cases:
            with self.subTest(f"Testing happy mixed list path: {test_case_title}"):
                self._assert_value_encodes_decodes(test_case_input)

                if test_case_title not in self.skip_assert_raise_type_error_test:
                    with self.assertRaises(TypeError):
                        json.loads(json.dumps(test_case_input))

    def test_happy_mixed_list(self):
        test_cases = [
            (["Hello World", 42, True], "str,int,bool in list"),
            ([None, 3.14, [1, 2, 3]], "None,float,list in list"),
            (["test", {"a": 1}, {1, 2, 3}], "str,dict,set in list"),

            ([datetime(2024, 1, 1), date(2024, 1, 1), time(12, 30, 45)], "datetime,date,time in list"),
            ([timedelta(days=1), Decimal("3.14159"), complex(1, 2)], "timedelta,Decimal,complex in list"),
            ([bytes([72, 101]), UUID('12345678-1234-5678-1234-567812345678'), "test"], "bytes,UUID,str in list"),

            ([OrderedDict([('a', 1)]), defaultdict(type(None), {'b': 2}), frozenset([1, 2])],
             "OrderedDict,defaultdict,frozenset in list"),
            (["a", 1, Decimal("3.14159")], "str,int,Decimal in list"),
            ([True, None, datetime(2024, 1, 1)], "bool,None,datetime in list"),
        ]

        for test_case_input, test_case_title in test_cases:
            with self.subTest(f"Testing happy mixed list path: {test_case_title}"):
                self._assert_value_encodes_decodes(test_case_input)

                if test_case_title not in self.skip_assert_raise_type_error_test:
                    with self.assertRaises(TypeError):
                        json.loads(json.dumps(test_case_input))

    def test_happy_list_dicts_mixed(self):
        test_cases = [
            (
                [
                     {"decimal": Decimal("3.14159"), "bytes": bytes([72, 101, 108, 108, 111])},
                     {"complex": complex(1, 2), "uuid": UUID('12345678-1234-5678-1234-567812345678')},
                     {"date": datetime(2024, 1, 1), "set": {1, 2, 3}}
                ],
                "list of dicts with decimal/bytes, complex/uuid, datetime/set"
            ), (
                [
                     {"ordered": OrderedDict([('a', 1)]), "default": defaultdict(type(None), {'x': 1})},
                     {"frozen": frozenset([1, 2, 3]), "time": time(12, 30, 45)},
                     {"delta": timedelta(days=1), "nested": {"a": 1, "b": 2}}
                ],
                "list of dicts with OrderedDict/defaultdict, frozenset/time, timedelta/dict"
            ), (
                [
                     {"bytes": bytes([65, 66, 67]), "decimal": Decimal("10.5"), "date": date(2024, 1, 1)},
                     {"uuid": UUID('12345678-1234-5678-1234-567812345678'), "complex": complex(3, 4), "set": {4, 5, 6}},
                     {"time": time(1, 2, 3), "delta": timedelta(hours=5), "list": [1, 2, 3]}
                ],
                "list of dicts with three mixed types each"
            ),
        ]

        for test_case_input, test_case_title in test_cases:
            with self.subTest(f"Testing happy list of dicts mixed path: {test_case_title}"):
                self._assert_value_encodes_decodes(test_case_input)

                encoded = encode_json(test_case_input)
                result = decode_json(encoded)

                for test_index, expected_test in enumerate(test_case_input):
                    for index, key in enumerate(expected_test):
                        expected_value = test_case_input[test_index][key]
                        result_value = result[test_index][key]
                        self.assertEqual(expected_value, result_value)

                        # Ordered dict, becomes regular dictionary. Since the idea is to extend json types fixing this
                        # issue is not within the scope of this feature
                        if test_case_title == "list of dicts with OrderedDict/defaultdict, frozenset/time, timedelta/dict":
                            continue
                        self.assertEqual(type(expected_value), type(result_value))

    def test_potential_candidates(self):
        """Test cases for types that could be added encoding/decoding in the future"""

        @dataclass
        class DataClassType:
            name: str
            value: int

        class NamedTupleType(NamedTuple):
            name: str
            value: int

        class EnumType_(Enum):
            ONE = 1
            TWO = 2

        potential_candidates = [
        #    (Counter(['a', 'b', 'a']), "Counter"), Encodes into other type
            (ChainMap({'a': 1}, {'b': 2}), "ChainMap"),
            (Queue(), "Queue"),
            (PriorityQueue(), "PriorityQueue"),

            (IPv4Address('192.168.1.1'), "IPv4Address"),
            (IPv6Address('2001:db8::1'), "IPv6Address"),

            (Path('/foo/bar.txt'), "Path"),

            (DataClassType("test", 42), "DataClass"),
            #(NamedTupleType("test", 42), "NamedTuple"),  Encodes into other type
            (EnumType_.ONE, "Enum"),

            #(re_compile(r'\d+'), "Pattern"),
            #(memoryview(b'Hello'), "memoryview"),
        ]

        for test_case_input, test_case_title in potential_candidates:
            with self.subTest(f"Testing potential candidate: {test_case_title}"):

                # fails with json out of the box
                with self.assertRaises(TypeError, msg=test_case_title):
                    result = json.dumps(test_case_input)
                    print(result)

                # Since these types are not yet added
                with self.assertRaises(TypeError,  msg=test_case_title):
                    result = json.dumps(test_case_input, cls=RedisDictJSONEncoder)
                    print(result)

    def test_format_of_earlier_versions_still_decodes(self):
        # Values stored by earlier versions must stay readable.
        test_cases = [
            ('{"a": {"__type__": "set", "value": "[1, 2]"}}', {"a": {1, 2}}),
            ('[{"__type__": "frozenset", "value": "[1]"}]', [frozenset({1})]),
            ('{"a": [1, 2], "b": {"__type__": "datetime", "value": "2024-01-01T12:30:45"}}',
             {"a": [1, 2], "b": datetime(2024, 1, 1, 12, 30, 45)}),
            ('{"1": "a"}', {"1": "a"}),
        ]
        for encoded, expected in test_cases:
            with self.subTest(encoded=encoded):
                self.assertEqual(json.loads(encoded, cls=RedisDictJSONDecoder), expected)
                self.assertEqual(decode_json(encoded), expected)


class TestJsonExtendedCodecContracts(unittest.TestCase):
    def test_nested_ordered_dict_and_defaultdict_preserve_exact_types(self):
        """Nested OrderedDict and defaultdict preserve exact outer types, key ordering, and inner tuples."""
        expected = {
            "ordered": OrderedDict([("z", (1, 2)), ("a", (3, 4))]),
            "default": defaultdict(type(None), {9: ("nine",)}),
        }

        encoded = encode_json(expected)
        result = decode_json(encoded)

        self.assertIs(type(result["ordered"]), OrderedDict)
        self.assertEqual(list(result["ordered"].keys()), ["z", "a"])
        self.assertIs(type(result["ordered"]["z"]), tuple)
        self.assertIs(type(result["default"]), defaultdict)
        self.assertIs(type(result["default"][9]), tuple)
        self.assertEqual(result, expected)

    def test_encode_json_with_explicit_encoding_reg_only(self):
        """Standalone encode_json(..., encoding_reg=...) serializes custom types without requiring decoding_reg."""
        class Item:
            def __init__(self, label):
                self.label = label

            def __eq__(self, other):
                return isinstance(other, Item) and self.label == other.label

        enc_reg = {"Item": lambda item: item.label}
        dec_reg = {"Item": Item}
        expected = [Item("alpha")]

        raw = encode_json(expected, encoding_reg=enc_reg)
        result = decode_json(raw, decoding_reg=dec_reg)

        self.assertEqual(result, expected)

    def test_decode_json_with_explicit_decoding_reg_propagates_to_inner_decoders(self):
        """Standalone decode_json(..., decoding_reg=...) propagates active decoding_reg into nested decoders."""
        class Leaf:
            def __init__(self, text):
                self.text = text

            def __eq__(self, other):
                return isinstance(other, Leaf) and self.text == other.text

        class Wrapper:
            def __init__(self, leaf):
                self.leaf = leaf

            def __eq__(self, other):
                return isinstance(other, Wrapper) and self.leaf == other.leaf

        enc_reg = {
            "Leaf": lambda leaf: leaf.text,
            "Wrapper": lambda w: json.dumps({"leaf": w.leaf}, cls=RedisDictJSONEncoder),
        }
        dec_reg = {
            "Leaf": Leaf,
            "Wrapper": lambda raw: Wrapper(json.loads(raw, cls=RedisDictJSONDecoder)["leaf"]),
        }
        expected = [Wrapper(Leaf("nested"))]

        raw = encode_json(expected, encoding_reg=enc_reg, decoding_reg=dec_reg)
        result = decode_json(raw, decoding_reg=dec_reg)

        self.assertEqual(result, expected)

    def test_encoder_encode_method_intercepts_registered_str_subclass(self):
        """Direct RedisDictJSONEncoder.encode() runs registered str-subclass encoders instead of leaking plaintext."""
        class CipherStr(str):
            pass

        enc_reg = {"CipherStr": lambda s: "enc:" + s[::-1]}
        dec_reg = {"CipherStr": lambda s: CipherStr(s[4:][::-1])}
        encoder = RedisDictJSONEncoder(encoding_reg=enc_reg, decoding_reg=dec_reg)

        raw = encoder.encode(CipherStr("topsecret"))
        result = decode_json(raw, decoding_reg=dec_reg)

        self.assertNotIn("topsecret", raw)
        self.assertIs(type(result), CipherStr)
        self.assertEqual(result, CipherStr("topsecret"))

    def test_encoder_subclass_calling_super_default_prepares_sibling_tuples(self):
        """Subclass default() calling super().default() on a child still tags sibling tuples and int-keyed dicts."""
        class Envelope:
            def __init__(self, stamp, coords):
                self.stamp = stamp
                self.coords = coords

        class EnvelopeEncoder(RedisDictJSONEncoder):
            def default(self, o):
                if isinstance(o, Envelope):
                    return {"stamp": super().default(o.stamp), "coords": o.coords, "map": {1: "one"}}
                return super().default(o)

        stamp = datetime(2024, 1, 1, 12, 0, 0)
        raw = json.dumps(Envelope(stamp, (3, 4)), cls=EnvelopeEncoder)
        result = decode_json(raw)

        self.assertEqual(result, {"stamp": stamp, "coords": (3, 4), "map": {1: "one"}})
        self.assertIs(type(result["coords"]), tuple)

    def test_encoder_check_circular_false_raises_recursion_error_on_cycle(self):
        """check_circular=False raises RecursionError rather than looping forever on circular containers."""
        cycle = {}
        cycle["self"] = cycle

        with self.assertRaisesRegex(RecursionError, "maximum recursion depth exceeded"):
            json.dumps(cycle, cls=RedisDictJSONEncoder, check_circular=False)

    def test_encode_json_with_empty_encoding_reg_rejects_bytes_and_fake_builtin_names(self):
        """Explicit encoding_reg={} does not fall back to str() corruption for bytes or allow builtin spoofing."""
        FakeDatetime = type("datetime", (), {"__str__": lambda self: "2024-01-01T00:00:00"})

        with self.assertRaisesRegex(TypeError, "bytes is not JSON serializable"):
            encode_json([b"abc"], encoding_reg={})
        with self.assertRaisesRegex(TypeError, "datetime is not JSON serializable"):
            encode_json([FakeDatetime()], encoding_reg={})

    def test_encoder_default_returning_fresh_temporaries_never_triggers_false_cycle_on_id_reuse(self):
        """Fresh temporary tuples and objects returned by default() are retained in seen until exited."""
        class Box:
            def __init__(self, inner):
                self.inner = inner

        class Step:
            def __init__(self, count):
                self.count = count

        class TempEncoder(RedisDictJSONEncoder):
            def default(self, o):
                if isinstance(o, Box):
                    return (o.inner, 1)
                if isinstance(o, Step):
                    return "done" if o.count == 0 else Step(o.count - 1)
                return super().default(o)

        nested_box = "leaf"
        for _ in range(12):
            nested_box = Box(nested_box)

        raw_box = json.dumps(nested_box, cls=TempEncoder)
        raw_step = json.dumps(Step(15), cls=TempEncoder)

        self.assertIn('"leaf"', raw_box)
        self.assertEqual(decode_json(raw_step), "done")

    def test_encoder_skipkeys_drops_unserializable_keys_and_preserves_shared_dags(self):
        """skipkeys=True drops unserializable keys while keeping valid tuple and str keys and sibling DAG refs."""
        class Unserializable:
            pass

        shared = (1, 2)
        payload = {shared: "keep_tuple", (shared, Unserializable()): "drop", "keep": shared}

        raw = json.dumps(payload, cls=RedisDictJSONEncoder, skipkeys=True)
        result = decode_json(raw)

        self.assertEqual(result, {(1, 2): "keep_tuple", "keep": (1, 2)})
        self.assertEqual(
            json.dumps({Unserializable(): 1, "ok": 2}, cls=RedisDictJSONEncoder, skipkeys=True),
            '{"ok": 2}',
        )

    def test_encoder_skipkeys_still_detects_ancestor_cycles_in_custom_keys(self):
        """skipkeys=True still detects circular references reached through custom key preparation."""
        class CycleKey:
            pass

        cyc_dict = {}
        cyc_dict[CycleKey()] = 1

        class SubCycleEncoder(RedisDictJSONEncoder):
            def default(self, o):
                if isinstance(o, CycleKey):
                    return [cyc_dict]
                return super().default(o)

        with self.assertRaisesRegex(ValueError, "Circular reference detected"):
            json.dumps(cyc_dict, cls=SubCycleEncoder, skipkeys=True)

    def test_encoder_sort_keys_canonicalizes_tagged_dicts_and_preserves_ordered_dict(self):
        """sort_keys=True deterministically orders heterogeneous keys while preserving OrderedDict insertion order."""
        enc_a = json.dumps({2: "b", "x": "c", 1: "a"}, cls=RedisDictJSONEncoder, sort_keys=True)
        enc_b = json.dumps({"x": "c", 1: "a", 2: "b"}, cls=RedisDictJSONEncoder, sort_keys=True)
        self.assertEqual(enc_a, enc_b)

        od = OrderedDict([("z", 1), ("a", 2)])
        raw_od = json.dumps(od, cls=RedisDictJSONEncoder, sort_keys=True)
        self.assertEqual(list(decode_json(raw_od).keys()), ["z", "a"])

    def test_decoder_chains_caller_object_hook(self):
        """Caller-supplied object_hook runs on non-tag JSON objects after tagged containers decode."""
        raw = encode_json({"tup": (1, 2), "inner": {"x": 10}})
        seen_keys = []

        def custom_hook(d):
            seen_keys.extend(sorted(d.keys()))
            return d

        result = json.loads(raw, cls=RedisDictJSONDecoder, object_hook=custom_hook)

        self.assertEqual(result, {"tup": (1, 2), "inner": {"x": 10}})
        self.assertEqual(seen_keys, ["x", "inner", "tup"])

    def test_decoder_chains_caller_object_pairs_hook(self):
        """Caller-supplied object_pairs_hook wraps plain JSON objects while still decoding tagged tuples."""
        raw = encode_json({"tup": (1, 2), "inner": {"x": 10}})

        result = json.loads(raw, cls=RedisDictJSONDecoder, object_pairs_hook=OrderedDict)

        self.assertIs(type(result), OrderedDict)
        self.assertIs(type(result["inner"]), OrderedDict)
        self.assertEqual(result["tup"], (1, 2))

    @unittest.skipUnless(sys.version_info >= (3, 15), "JSONDecoder array_hook was added in Python 3.15")
    def test_decoder_supports_python_315_array_hook(self):
        """Python 3.15 array_hook=tuple decodes tagged tuples alongside plain JSON arrays."""
        raw = encode_json({"tup": (1, 2), "arr": [3, 4]})

        result = json.loads(raw, cls=RedisDictJSONDecoder, array_hook=tuple)

        self.assertEqual(result, {"tup": (1, 2), "arr": (3, 4)})

    def test_untrusted_malformed_type_tags_in_raw_json_decode_as_plain_dicts(self):
        """Non-string '__type__' values or extra keys in untrusted JSON decode safely as plain dicts."""
        self.assertEqual(
            decode_json('{"__type__": [1, 2], "value": "42"}'),
            {"__type__": [1, 2], "value": "42"},
        )
        self.assertEqual(
            decode_json('{"__type__": "int", "value": "42", "extra": "keep"}'),
            {"__type__": "int", "value": "42", "extra": "keep"},
        )


class TestJsonDepthAndWidthBoundaries(unittest.TestCase):
    def test_depth_boundary_zero_and_one_across_all_seven_containers(self):
        """Boundary: depth 0 (empty) and depth 1 (single extended leaf) preserve exact types for all 7 containers."""
        class Leaf:
            def __init__(self, tag):
                self.tag = tag

            def __eq__(self, other):
                return isinstance(other, Leaf) and self.tag == other.tag

            def __hash__(self):
                return hash((Leaf, self.tag))

        enc_reg = {"Leaf": lambda x: x.tag}
        dec_reg = {"Leaf": Leaf}
        leaf = Leaf("v")

        cases = [
            ("empty_list", []),
            ("empty_dict", {}),
            ("empty_tuple", ()),
            ("empty_set", set()),
            ("empty_frozenset", frozenset()),
            ("empty_ordered", OrderedDict()),
            ("empty_default", defaultdict(type(None))),
            ("one_list", [leaf]),
            ("one_plain_dict", {"k": leaf}),
            ("one_int_dict", {1: leaf}),
            ("one_tuple", (leaf,)),
            ("one_set", {leaf}),
            ("one_frozenset", frozenset({leaf})),
            ("one_ordered", OrderedDict([("k", leaf)])),
            ("one_default", defaultdict(type(None), {"k": leaf})),
        ]
        for label, expected in cases:
            with self.subTest(case=label):
                raw = encode_json(expected, encoding_reg=enc_reg, decoding_reg=dec_reg)
                result = decode_json(raw, decoding_reg=dec_reg)
                self.assertIs(type(result), type(expected))
                self.assertEqual(result, expected)

    def test_depth_boundary_check_circular_false_exact_limit_and_limit_plus_one(self):
        """Boundary: check_circular=False succeeds up to recursionlimit and raises RecursionError at limit + 1."""
        old_limit = sys.getrecursionlimit()
        try:
            sys.setrecursionlimit(250)
            safe_depth = 250 if sys.version_info >= (3, 12) else 180
            within_limit = 0
            for _ in range(safe_depth):
                within_limit = [within_limit]

            raw = json.dumps(within_limit, cls=RedisDictJSONEncoder, check_circular=False)
            self.assertIsNotNone(decode_json(raw))

            past_limit = 0
            for _ in range(251):
                past_limit = [past_limit]

            with self.assertRaisesRegex(RecursionError, "maximum recursion depth exceeded"):
                json.dumps(past_limit, cls=RedisDictJSONEncoder, check_circular=False)
        finally:
            sys.setrecursionlimit(old_limit)

    def test_depth_boundary_deep_plain_dicts_and_lists_and_ceiling_recursion_error(self):
        """Boundary: deep plain dicts/lists round-trip up to C json limit and raise clean RecursionError past it."""
        class Leaf:
            def __init__(self, name):
                self.name = name

            def __eq__(self, other):
                return isinstance(other, Leaf) and self.name == other.name

        enc_reg = {"Leaf": lambda x: x.name}
        dec_reg = {"Leaf": Leaf}
        leaf = Leaf("bottom")

        if sys.version_info >= (3, 12):
            safe_depth = 5000
            over_depth = 40000
        else:
            safe_depth = 900
            over_depth = 1050

        deep_dict = leaf
        deep_list = leaf
        for _ in range(safe_depth):
            deep_dict = {"k": deep_dict}
            deep_list = [deep_list]

        dec_dict = decode_json(encode_json(deep_dict, encoding_reg=enc_reg, decoding_reg=dec_reg), decoding_reg=dec_reg)
        dec_list = decode_json(encode_json(deep_list, encoding_reg=enc_reg, decoding_reg=dec_reg), decoding_reg=dec_reg)
        for _ in range(safe_depth):
            dec_dict = dec_dict["k"]
            dec_list = dec_list[0]
        self.assertEqual(dec_dict, leaf)
        self.assertEqual(dec_list, leaf)

        if sys.version_info < (3, 14):
            # Python 3.8-3.11 cap C _json at sys.getrecursionlimit(); 3.12-3.13 cap at C_RECURSION_LIMIT.
            # Python 3.14+ uses OS thread stack byte bounds (RLIMIT_STACK), which vary by CPU/OS.
            too_deep = "x"
            for _ in range(over_depth):
                too_deep = {"k": too_deep}
            with self.assertRaises(RecursionError):
                encode_json(too_deep)

        if sys.version_info < (3, 12):
            old_limit = sys.getrecursionlimit()
            try:
                sys.setrecursionlimit(2500)
                scaled = leaf
                for _ in range(2000):
                    scaled = {"k": scaled}
                cur = decode_json(encode_json(scaled, encoding_reg=enc_reg, decoding_reg=dec_reg), decoding_reg=dec_reg)
                for _ in range(2000):
                    cur = cur["k"]
                self.assertEqual(cur, leaf)
            finally:
                sys.setrecursionlimit(old_limit)

    def test_depth_boundary_deep_tagged_dicts_ordered_dicts_defaultdicts_and_tuples(self):
        """Boundary: deep int-keyed dicts, '__type__' dicts, OrderedDicts, defaultdicts, and tuples keep exact types."""
        if sys.version_info >= (3, 12):
            safe_depth = 1500
            over_depth = 20000
        else:
            safe_depth = 250
            over_depth = 400

        int_dict = "leaf"
        dunder_dict = "leaf"
        ord_dict = "leaf"
        def_dict = "leaf"
        tup_chain = "leaf"
        for _ in range(safe_depth):
            int_dict = {1: int_dict}
            dunder_dict = {"__type__": "user", "next": dunder_dict}
            ord_dict = OrderedDict([("k", ord_dict)])
            def_dict = defaultdict(type(None), {"k": def_dict})
            tup_chain = (tup_chain,)

        res_int = decode_json(encode_json(int_dict))
        res_dunder = decode_json(encode_json(dunder_dict))
        res_ord = decode_json(encode_json(ord_dict))
        res_def = decode_json(encode_json(def_dict))
        res_tup = decode_json(encode_json(tup_chain))
        for _ in range(safe_depth):
            self.assertIs(type(res_int), dict)
            res_int = res_int[1]
            self.assertEqual(res_dunder["__type__"], "user")
            res_dunder = res_dunder["next"]
            self.assertIs(type(res_ord), OrderedDict)
            res_ord = res_ord["k"]
            self.assertIs(type(res_def), defaultdict)
            res_def = res_def["k"]
            self.assertIs(type(res_tup), tuple)
            res_tup = res_tup[0]
        self.assertEqual((res_int, res_dunder, res_ord, res_def, res_tup), ("leaf",) * 5)

        if sys.version_info < (3, 14):
            over_ord = "leaf"
            for _ in range(over_depth):
                over_ord = OrderedDict([("k", over_ord)])
            with self.assertRaises(RecursionError):
                encode_json(over_ord)

    def test_depth_boundary_custom_inside_custom_composition_depths_and_recursion_guard(self):
        """Boundary: custom-in-custom works at depth 0, 1, 6 (JSON) and 50 (linear), raising RecursionError on cycle."""
        class JsonNode:
            def __init__(self, label, child=None):
                self.label = label
                self.child = child

            def __eq__(self, other):
                return isinstance(other, JsonNode) and self.label == other.label and self.child == other.child

        enc_reg = {
            "JsonNode": lambda n: json.dumps({"label": n.label, "child": n.child}, cls=RedisDictJSONEncoder),
        }
        dec_reg = {
            "JsonNode": lambda s: JsonNode(**json.loads(s, cls=RedisDictJSONDecoder)),
        }

        for depth in (0, 1, 6):
            node = JsonNode("leaf")
            for idx in range(depth):
                node = JsonNode("d{}".format(idx), node)
            raw = encode_json([node], encoding_reg=enc_reg, decoding_reg=dec_reg)
            self.assertEqual(decode_json(raw, decoding_reg=dec_reg), [node])

        class LinearNode:
            def __init__(self, tag, child=None):
                self.tag = tag
                self.child = child

            def __eq__(self, other):
                return isinstance(other, LinearNode) and self.tag == other.tag and self.child == other.child

        def lin_enc(n):
            return n.tag if n.child is None else "{}>{}".format(n.tag, lin_enc(n.child))

        def lin_dec(s):
            parts = s.split(">", 1)
            return LinearNode(parts[0], None if len(parts) == 1 else lin_dec(parts[1]))

        lin = LinearNode("leaf")
        for idx in range(50):
            lin = LinearNode("L{}".format(idx), lin)
        raw_lin = encode_json([lin], encoding_reg={"LinearNode": lin_enc}, decoding_reg={"LinearNode": lin_dec})
        self.assertEqual(decode_json(raw_lin, decoding_reg={"LinearNode": lin_dec}), [lin])

        cyc = JsonNode("self")
        cyc.child = cyc
        with self.assertRaises(RecursionError):
            encode_json([cyc], encoding_reg=enc_reg, decoding_reg=dec_reg)

        # Verify active registries were cleanly restored after RecursionError
        self.assertEqual(decode_json(encode_json({"ok": (1, 2)})), {"ok": (1, 2)})

    def test_width_boundaries_zero_one_batch_and_two_thousand_entries(self):
        """Boundary: container widths 0, 1, 199, 200, 201, and 2000 round-trip with extended types."""
        class Entry:
            def __init__(self, idx):
                self.idx = idx

            def __eq__(self, other):
                return isinstance(other, Entry) and self.idx == other.idx

        enc_reg = {"Entry": lambda e: str(e.idx)}
        dec_reg = {"Entry": lambda s: Entry(int(s))}

        for width in (0, 1, 199, 200, 201, 2000):
            with self.subTest(width=width):
                plain = {"k{}".format(i): Entry(i) for i in range(width)}
                tagged = {i: Entry(i) for i in range(width)}
                self.assertEqual(
                    decode_json(encode_json(plain, encoding_reg=enc_reg, decoding_reg=dec_reg), decoding_reg=dec_reg),
                    plain,
                )
                self.assertEqual(
                    decode_json(encode_json(tagged, encoding_reg=enc_reg, decoding_reg=dec_reg), decoding_reg=dec_reg),
                    tagged,
                )


class TestJsonSubclassesCyclesAndEdgeCases(unittest.TestCase):
    def test_registered_subclasses_of_all_json_native_types_round_trip_as_values_and_keys(self):
        """Subclasses of str, int, IntEnum, float, NamedTuple, tuple, list, dict, set, frozenset, OrderedDict, defaultdict."""
        from enum import IntEnum

        class CipherStr(str):
            pass

        class SmallInt(int):
            pass

        class Priority(IntEnum):
            LOW = 1
            HIGH = 2

        class Score(float):
            pass

        class Point(NamedTuple):
            x: int
            y: int

        class PairTuple(tuple):
            pass

        class TaggedList(list):
            pass

        class TaggedDict(dict):
            pass

        class TaggedSet(set):
            pass

        class TaggedFrozenSet(frozenset):
            pass

        class TaggedOrderedDict(OrderedDict):
            pass

        class TaggedDefaultDict(defaultdict):
            pass

        enc_reg = {
            "CipherStr": lambda s: "enc:" + s[::-1],
            "SmallInt": lambda n: str(int(n)),
            "Priority": lambda p: str(int(p)),
            "Score": lambda f: repr(float(f)),
            "Point": lambda p: "{},{}".format(p.x, p.y),
            "PairTuple": lambda t: encode_json(list(t)),
            "TaggedList": lambda xs: encode_json(list(xs)),
            "TaggedDict": lambda d: encode_json(dict(d)),
            "TaggedSet": lambda s: encode_json(list(s)),
            "TaggedFrozenSet": lambda s: encode_json(list(s)),
            "TaggedOrderedDict": lambda d: encode_json(list(d.items())),
            "TaggedDefaultDict": lambda d: encode_json(dict(d)),
        }
        dec_reg = {
            "CipherStr": lambda s: CipherStr(s[4:][::-1]),
            "SmallInt": lambda s: SmallInt(int(s)),
            "Priority": lambda s: Priority(int(s)),
            "Score": lambda s: Score(float(s)),
            "Point": lambda s: Point(*map(int, s.split(","))),
            "PairTuple": lambda s: PairTuple(decode_json(s)),
            "TaggedList": lambda s: TaggedList(decode_json(s)),
            "TaggedDict": lambda s: TaggedDict(decode_json(s)),
            "TaggedSet": lambda s: TaggedSet(decode_json(s)),
            "TaggedFrozenSet": lambda s: TaggedFrozenSet(decode_json(s)),
            "TaggedOrderedDict": lambda s: TaggedOrderedDict(decode_json(s)),
            "TaggedDefaultDict": lambda s: TaggedDefaultDict(type(None), decode_json(s)),
        }

        payload = {
            "values": [
                CipherStr(""),
                CipherStr("secret"),
                SmallInt(7),
                Priority.HIGH,
                Score(2.5),
                Point(3, 4),
                PairTuple((8, 9)),
                TaggedList([Point(1, 2)]),
                TaggedDict({"inner": CipherStr("hidden")}),
                TaggedSet({CipherStr("member")}),
                TaggedFrozenSet({Point(5, 6)}),
                TaggedOrderedDict([("z", 1), ("a", 2)]),
                TaggedDefaultDict(type(None), {"k": SmallInt(3)}),
            ],
            "key_map": {
                CipherStr("k_str"): "v1",
                SmallInt(42): "v2",
                Priority.LOW: "v3",
                Score(1.25): "v4",
                Point(9, 10): "v5",
                PairTuple(("a", "b")): "v6",
                TaggedFrozenSet({1, 2}): "v7",
            },
        }

        raw = encode_json(payload, encoding_reg=enc_reg, decoding_reg=dec_reg)
        self.assertNotIn("secret", raw)
        self.assertNotIn("hidden", raw)
        self.assertNotIn("k_str", raw)

        result = decode_json(raw, decoding_reg=dec_reg)
        self.assertEqual(result, payload)
        for got, exp in zip(result["values"], payload["values"]):
            self.assertIs(type(got), type(exp))
        self.assertEqual({type(k) for k in result["key_map"]}, {type(k) for k in payload["key_map"]})

    def test_unregistered_subclasses_of_all_json_native_types_raise_type_error_as_values_and_keys(self):
        """Unregistered subclasses of str, int, IntEnum, float, NamedTuple, tuple, list, dict raise TypeError."""
        from enum import IntEnum

        class UnregStr(str):
            pass

        class UnregInt(int):
            pass

        class UnregIntEnum(IntEnum):
            ONE = 1

        class UnregFloat(float):
            pass

        class UnregNamedTuple(NamedTuple):
            x: int

        class UnregTuple(tuple):
            pass

        class UnregList(list):
            pass

        class UnregDict(dict):
            pass

        class UnregSet(set):
            pass

        class UnregFrozenSet(frozenset):
            pass

        class UnregOrderedDict(OrderedDict):
            pass

        class UnregDefaultDict(defaultdict):
            pass

        value_samples = [
            UnregStr("secret"),
            UnregInt(1),
            UnregIntEnum.ONE,
            UnregFloat(1.5),
            UnregNamedTuple(1),
            UnregTuple((1,)),
            UnregList([1]),
            UnregDict({"a": 1}),
            UnregSet({1}),
            UnregFrozenSet({1}),
            UnregOrderedDict([("a", 1)]),
            UnregDefaultDict(type(None), {"a": 1}),
        ]
        for sample in value_samples:
            with self.subTest(value_cls=type(sample).__name__):
                with self.assertRaisesRegex(TypeError, "is not JSON serializable"):
                    encode_json([sample])
                with self.assertRaisesRegex(TypeError, "is not JSON serializable"):
                    encode_json({"val": sample})

        key_samples = [
            UnregStr("k"),
            UnregInt(1),
            UnregIntEnum.ONE,
            UnregFloat(1.5),
            UnregNamedTuple(1),
            UnregTuple((1,)),
            UnregFrozenSet({1}),
        ]
        for key_sample in key_samples:
            with self.subTest(key_cls=type(key_sample).__name__):
                with self.assertRaisesRegex(TypeError, "is not JSON serializable"):
                    encode_json({key_sample: "v"})

    @unittest.skipUnless(sys.version_info >= (3, 11), "enum.StrEnum was added in Python 3.11")
    def test_str_enum_subclass_registered_and_unregistered_as_values_and_keys(self):
        """StrEnum round-trips with exact type when registered and raises TypeError when unregistered."""
        from enum import StrEnum

        class Role(StrEnum):
            ADMIN = "admin"
            GUEST = "guest"

        with self.assertRaisesRegex(TypeError, "Role is not JSON serializable"):
            encode_json([Role.ADMIN])
        with self.assertRaisesRegex(TypeError, "Role is not JSON serializable"):
            encode_json({Role.ADMIN: 1})

        enc_reg = {"Role": lambda r: r.value}
        dec_reg = {"Role": Role}
        expected = {"roles": [Role.ADMIN], "by_role": {Role.GUEST: True}}

        raw = encode_json(expected, encoding_reg=enc_reg, decoding_reg=dec_reg)
        result = decode_json(raw, decoding_reg=dec_reg)

        self.assertEqual(result, expected)
        self.assertIs(type(result["roles"][0]), Role)
        self.assertIs(type(next(iter(result["by_role"].keys()))), Role)

    def test_encoder_encode_and_iterencode_str_subclass_boundaries(self):
        """encode() and iterencode() encrypt empty, 1-char, Unicode, and delimiter str subclasses and reject unregistered."""
        class Secret(str):
            pass

        with self.assertRaisesRegex(TypeError, "Secret is not JSON serializable"):
            RedisDictJSONEncoder().encode(Secret("leak"))
        with self.assertRaisesRegex(TypeError, "Secret is not JSON serializable"):
            list(RedisDictJSONEncoder().iterencode(Secret("leak")))

        enc_reg = {"Secret": lambda s: "c:" + s[::-1]}
        dec_reg = {"Secret": lambda s: Secret(s[2:][::-1])}
        encoder = RedisDictJSONEncoder(encoding_reg=enc_reg, decoding_reg=dec_reg, ensure_ascii=False)

        for text in ("", "x", "héllo🔒", 'a:b"c\n'):
            with self.subTest(text=text):
                secret = Secret(text)
                raw_enc = encoder.encode(secret)
                raw_iter = "".join(encoder.iterencode(secret))
                self.assertEqual(raw_enc, raw_iter)
                if len(text) > 1:
                    self.assertNotIn(text, raw_enc)
                decoded = decode_json(raw_enc, decoding_reg=dec_reg)
                self.assertIs(type(decoded), Secret)
                self.assertEqual(decoded, secret)

    def test_unregistered_spoofing_of_all_twenty_builtin_type_names_raises_type_error(self):
        """Unregistered classes named after any of the 20 built-in registry types raise TypeError instead of spoofing."""
        builtin_names = [
            "str", "int", "float", "bool", "NoneType",
            "list", "dict", "tuple", "set", "frozenset", "OrderedDict", "defaultdict",
            "datetime", "date", "time", "timedelta", "Decimal", "complex", "bytes", "UUID",
        ]
        for name in builtin_names:
            with self.subTest(spoof_name=name):
                Spoof = type(name, (), {"__str__": lambda self: "1"})
                with self.assertRaisesRegex(TypeError, "is not JSON serializable"):
                    encode_json([Spoof()])
                with self.assertRaisesRegex(TypeError, "is not JSON serializable"):
                    encode_json({Spoof(): "v"})

    def test_cycles_raise_value_error_across_all_container_and_default_topologies(self):
        """Self-cycles and multi-hop cycles across list, plain/tagged dict, OrderedDict, defaultdict, and default() raise."""
        cyc_list = []
        cyc_list.append(cyc_list)

        cyc_plain = {}
        cyc_plain["self"] = cyc_plain

        cyc_int = {}
        cyc_int[1] = cyc_int

        cyc_dunder = {"__type__": "user"}
        cyc_dunder["self"] = cyc_dunder

        cyc_ord = OrderedDict()
        cyc_ord["self"] = cyc_ord

        cyc_def = defaultdict(type(None))
        cyc_def["self"] = cyc_def

        hop_a = {}
        hop_od = OrderedDict([("back", hop_a)])
        hop_a["chain"] = [(hop_od,)]

        for label, payload in [
            ("list", cyc_list),
            ("plain_dict", cyc_plain),
            ("int_dict", cyc_int),
            ("dunder_dict", cyc_dunder),
            ("ordered_dict", cyc_ord),
            ("default_dict", cyc_def),
            ("multi_hop", hop_a),
        ]:
            with self.subTest(topology=label):
                with self.assertRaisesRegex(ValueError, "Circular reference detected"):
                    encode_json(payload)

        class LoopNode:
            pass

        loop_root = {"node": LoopNode()}

        class LoopEncoder(RedisDictJSONEncoder):
            def default(self, o):
                if isinstance(o, LoopNode):
                    return loop_root
                return super().default(o)

        with self.assertRaisesRegex(ValueError, "Circular reference detected"):
            json.dumps(loop_root, cls=LoopEncoder)

    def test_diamond_dags_and_same_tuple_as_key_and_value_round_trip(self):
        """Shared DAG nodes across mixed containers and {shared_tuple: shared_tuple} serialize without false cycle errors."""
        shared_tup = (1, "two")
        shared_ord = OrderedDict([("t", shared_tup)])
        shared_map = {shared_tup: shared_tup, "ord": shared_ord}
        dag = {"left": [shared_map, shared_ord], "right": (shared_map, shared_tup)}

        result = decode_json(encode_json(dag))

        self.assertEqual(result, dag)
        self.assertIs(type(result["left"][1]), OrderedDict)
        self.assertEqual(result["left"][0][(1, "two")], (1, "two"))

    def test_freelist_id_reuse_across_tuples_lists_dicts_and_objects_at_depths_1_12_50(self):
        """Fresh temporary tuples, lists, dicts, and custom objects returned by default() never false-trigger cycles."""
        class Wrap:
            def __init__(self, kind, inner):
                self.kind = kind
                self.inner = inner

        class Step:
            def __init__(self, remaining):
                self.remaining = remaining

        class AllocEncoder(RedisDictJSONEncoder):
            def default(self, o):
                if isinstance(o, Wrap):
                    if o.kind == "tuple":
                        return (o.inner, 1)
                    if o.kind == "list":
                        return [o.inner, 1]
                    return {"next": o.inner}
                if isinstance(o, Step):
                    return "ok" if o.remaining == 0 else Step(o.remaining - 1)
                return super().default(o)

        for depth in (1, 12, 50):
            for kind in ("tuple", "list", "dict"):
                with self.subTest(depth=depth, kind=kind):
                    cur = "leaf"
                    for _ in range(depth):
                        cur = Wrap(kind, cur)
                    raw = json.dumps(cur, cls=AllocEncoder)
                    self.assertIn('"leaf"', raw)
            self.assertEqual(decode_json(json.dumps(Step(depth), cls=AllocEncoder)), "ok")

    def test_non_weakrefable_slots_and_c_builtin_encoders_work_without_weakref_errors(self):
        """Callable encoders with __slots__ = () (non-weakrefable) and C builtins round-trip cleanly."""
        import weakref

        class SlottedCodec:
            __slots__ = ()

            def __call__(self, val):
                return "slot:" + val.text

        class Boxed:
            def __init__(self, text):
                self.text = text

            def __eq__(self, other):
                return isinstance(other, Boxed) and self.text == other.text

        slotted_enc = SlottedCodec()
        with self.assertRaises(TypeError):
            weakref.ref(slotted_enc)
        with self.assertRaises(TypeError):
            weakref.ref(float.hex)

        class HexFloat(float):
            pass

        enc_reg = {"Boxed": slotted_enc, "HexFloat": float.hex}
        dec_reg = {"Boxed": lambda s: Boxed(s[5:]), "HexFloat": HexFloat.fromhex}
        expected = [Boxed("alpha"), {"b": (Boxed("beta"), HexFloat(1.5))}]

        raw = encode_json(expected, encoding_reg=enc_reg, decoding_reg=dec_reg)
        decoded = decode_json(raw, decoding_reg=dec_reg)
        self.assertEqual(decoded, expected)
        self.assertIs(type(decoded[1]["b"][1]), HexFloat)

    def test_reentrant_shared_encoder_instance_preserves_sibling_tuples_and_tagged_dicts(self):
        """Re-entering the same RedisDictJSONEncoder instance inside a custom encoder preserves outer tuple/dict tags."""
        class Inner:
            def __init__(self, val):
                self.val = val

            def __eq__(self, other):
                return isinstance(other, Inner) and self.val == other.val

        class Outer:
            def __init__(self, inner):
                self.inner = inner

        enc_reg = {"Inner": lambda i: str(i.val)}
        dec_reg = {"Inner": lambda s: Inner(int(s))}

        class ReentrantEncoder(RedisDictJSONEncoder):
            def default(self, o):
                if isinstance(o, Outer):
                    nested_json = self.encode({"in": o.inner})
                    return {"embedded": nested_json, "sibling_tuple": (1, 2), "sibling_map": {7: "seven"}}
                return super().default(o)

        shared_encoder = ReentrantEncoder(encoding_reg=enc_reg, decoding_reg=dec_reg)
        raw = shared_encoder.encode(Outer(Inner(99)))
        decoded = decode_json(raw, decoding_reg=dec_reg)

        self.assertIs(type(decoded["sibling_tuple"]), tuple)
        self.assertEqual(decoded["sibling_tuple"], (1, 2))
        self.assertEqual(decoded["sibling_map"], {7: "seven"})
        self.assertEqual(decode_json(decoded["embedded"], decoding_reg=dec_reg), {"in": Inner(99)})

    def test_encoder_flags_ensure_ascii_allow_nan_indent_and_separators(self):
        """JSONEncoder flags ensure_ascii, allow_nan, indent, and separators behave identically to stdlib json."""
        import math

        raw_utf8 = json.dumps({"msg": ("café",)}, cls=RedisDictJSONEncoder, ensure_ascii=False)
        self.assertIn("café", raw_utf8)
        self.assertEqual(decode_json(raw_utf8), {"msg": ("café",)})

        for special in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(special=special):
                with self.assertRaises(ValueError):
                    json.dumps({"x": (special,)}, cls=RedisDictJSONEncoder, allow_nan=False)

        specials = decode_json(encode_json([float("inf"), float("-inf"), float("nan")]))
        self.assertEqual(specials[0], float("inf"))
        self.assertEqual(specials[1], float("-inf"))
        self.assertTrue(math.isnan(specials[2]))

        compact = json.dumps({"a": [1, 2]}, cls=RedisDictJSONEncoder, separators=(",", ":"))
        self.assertEqual(compact, '{"a":[1,2]}')
        indented = json.dumps({"a": 1}, cls=RedisDictJSONEncoder, indent=2)
        self.assertIn('\n  "a": 1\n', indented)

    def test_decoder_flags_parse_float_parse_int_raw_decode_offset_and_hook_precedence(self):
        """JSONDecoder supports parse_float, parse_int, raw_decode(idx>0) with context, and object_pairs_hook priority."""
        parsed = json.loads(
            '{"f": 1.25, "i": 7, "t": {"__type__": "tuple", "value": [1, 2]}}',
            cls=RedisDictJSONDecoder,
            parse_float=Decimal,
            parse_int=str,
        )
        self.assertEqual(parsed["f"], Decimal("1.25"))
        self.assertEqual(parsed["i"], "7")
        self.assertEqual(parsed["t"], ("1", "2"))

        class Tok:
            def __init__(self, v):
                self.v = v

            def __eq__(self, other):
                return isinstance(other, Tok) and self.v == other.v

        class Bag:
            def __init__(self, tok):
                self.tok = tok

            def __eq__(self, other):
                return isinstance(other, Bag) and self.tok == other.tok

        enc_reg = {
            "Tok": lambda t: t.v,
            "Bag": lambda b: json.dumps({"tok": b.tok}, cls=RedisDictJSONEncoder),
        }
        dec_reg = {
            "Tok": Tok,
            "Bag": lambda s: Bag(json.loads(s, cls=RedisDictJSONDecoder)["tok"]),
        }
        doc = "   " + encode_json([Bag(Tok("ok"))], encoding_reg=enc_reg, decoding_reg=dec_reg) + "  trailing"
        decoder = RedisDictJSONDecoder(decoding_reg=dec_reg)
        obj, end_idx = decoder.raw_decode(doc, idx=3)
        self.assertEqual(obj, [Bag(Tok("ok"))])
        self.assertEqual(doc[end_idx:], "  trailing")

        obj_hook_called = []
        both = json.loads(
            encode_json({"a": 1, "t": (2, 3)}),
            cls=RedisDictJSONDecoder,
            object_hook=lambda d: obj_hook_called.append(d) or d,
            object_pairs_hook=OrderedDict,
        )
        self.assertEqual(obj_hook_called, [])
        self.assertIs(type(both), OrderedDict)
        self.assertEqual(both["t"], (2, 3))

    def test_full_key_type_coercion_and_dunder_type_marker_spoofing_matrices(self):
        """All coercion-prone key combinations and all 12 '__type__' marker shapes preserve exact types."""
        int_and_none_keys = {
            "1": "s1",
            1: "i1",
            "0": "s0",
            0: "i0",
            None: "n",
            "None": "sN",
            "null": "sn",
            (1, True): "tup_bool",
        }
        dec_ints = decode_json(encode_json(int_and_none_keys))
        self.assertEqual(dec_ints, int_and_none_keys)
        self.assertEqual({(type(k), k) for k in dec_ints}, {(type(k), k) for k in int_and_none_keys})

        bool_and_str_keys = {
            True: "bt",
            False: "bf",
            "true": "st",
            "True": "sT",
            "false": "sf",
            "False": "sF",
            "1": "s1",
            "0": "s0",
        }
        dec_bools = decode_json(encode_json(bool_and_str_keys))
        self.assertEqual(dec_bools, bool_and_str_keys)
        self.assertEqual({(type(k), k) for k in dec_bools}, {(type(k), k) for k in bool_and_str_keys})

        marker_shapes = [
            {},
            {"__type__": "int"},
            {"value": "1"},
            {"__type__": "int", "value": "1"},
            {"__type__": "tuple", "value": [1, 2]},
            {"__type__": "OrderedDict", "value": [["a", 1]]},
            {"__type__": "defaultdict", "value": [["a", 1]]},
            {"__type__": "UnknownType", "value": "x"},
            {"__type__": None, "value": 1},
            {"__type__": [1, 2], "value": 1},
            {"__type__": {"nested": 1}, "value": 1},
            OrderedDict([("__type__", "int"), ("value", "1")]),
            defaultdict(type(None), {"__type__": "int", "value": "1"}),
        ]
        for idx, shape in enumerate(marker_shapes):
            with self.subTest(shape_idx=idx):
                res = decode_json(encode_json(shape))
                self.assertIs(type(res), type(shape))
                self.assertEqual(res, shape)


if __name__ == '__main__':
    unittest.main()
