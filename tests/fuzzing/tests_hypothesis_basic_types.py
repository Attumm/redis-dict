import unittest

from hypothesis import given, strategies as st

from redis_dict import RedisDict, PythonRedisDict


def _create_hypothesis_suite(dict_cls, namespace):
    class _HypothesisSuite(unittest.TestCase):
        @classmethod
        def setUpClass(cls):
            cls.r = dict_cls(namespace=namespace)

        @classmethod
        def tearDownClass(cls):
            cls.r.clear()

        def setUp(self):
            self.r.clear()

        def tearDown(self):
            self.r.clear()

        @given(key=st.text(min_size=1), value=st.text())
        def test_set_get_text(self, key, value):
            self.r[key] = value
            self.assertEqual(self.r[key], value)

        @given(key=st.text(min_size=1), value=st.integers())
        def test_set_get_integer(self, key, value):
            self.r[key] = value
            self.assertEqual(self.r[key], value)

        @given(key=st.text(min_size=1), value=st.floats(allow_nan=False, allow_infinity=False))
        def test_set_get_float(self, key, value):
            self.r[key] = value
            self.assertEqual(self.r[key], value)

        @given(key=st.text(min_size=1), value=st.booleans())
        def test_set_get_boolean(self, key, value):
            self.r[key] = value
            self.assertEqual(self.r[key], value)

        @given(key=st.text(min_size=1), value=st.none())
        def test_set_get_none(self, key, value):
            self.r[key] = value
            self.assertEqual(self.r[key], value)

        @given(key=st.text(min_size=1), value=st.lists(st.integers()))
        def test_set_get_list_of_integers(self, key, value):
            self.r[key] = value
            self.assertEqual(self.r[key], value)

        @given(key=st.text(min_size=1), value=st.lists(st.text()))
        def test_set_get_list_of_text(self, key, value):
            self.r[key] = value
            self.assertEqual(self.r[key], value)

        @given(key=st.text(min_size=1), value=st.dictionaries(st.text(min_size=1), st.text()))
        def test_set_get_dictionary(self, key, value):
            self.r[key] = value
            self.assertEqual(self.r[key], value)

        @given(key=st.text(min_size=1), value=st.dictionaries(st.text(min_size=1), st.integers()))
        def test_set_get_dictionary_with_integer_values(self, key, value):
            self.r[key] = value
            self.assertEqual(self.r[key], value)

        @given(key=st.text(min_size=1),
               value=st.dictionaries(st.text(min_size=1), st.floats(allow_nan=False, allow_infinity=False)))
        def test_set_get_dictionary_with_float_values(self, key, value):
            self.r[key] = value
            self.assertEqual(self.r[key], value)

        @given(key=st.text(min_size=1), value=st.dictionaries(st.text(min_size=1), st.lists(st.integers())))
        def test_set_get_dictionary_with_list_values(self, key, value):
            self.r[key] = value
            self.assertEqual(self.r[key], value)

        @given(key=st.text(min_size=1),
               value=st.dictionaries(st.text(min_size=1), st.dictionaries(st.text(min_size=1), st.text())))
        def test_set_get_nested_dictionary(self, key, value):
            """
            Test setting and getting a nested dictionary.
            """
            self.r[key] = value
            self.assertEqual(self.r[key], value)

        @given(key=st.text(min_size=1), value=st.lists(st.lists(st.integers())))
        def test_set_get_nested_list(self, key, value):
            """
            Test setting and getting a nested list.
            """
            self.r[key] = value
            self.assertEqual(self.r[key], value)

        @given(key=st.text(min_size=1),
               value=st.tuples(st.integers(), st.text(), st.floats(allow_nan=False, allow_infinity=False), st.booleans()))
        def test_set_get_tuple(self, key, value):
            """
            Test setting and getting a tuple.
            """
            self.r[key] = value
            self.assertEqual(self.r[key], value)

        @given(key=st.text(min_size=1), value=st.sets(st.integers()))
        def test_set_get_set(self, key, value):
            """
            Test setting and getting a set.
            """
            self.r[key] = value
            self.assertEqual(self.r[key], value)

    return _HypothesisSuite


class TestRedisDictWithHypothesis(_create_hypothesis_suite(RedisDict, "test_with_fuzzing")):
    """
    A test suite employing Hypothesis for property-based testing of RedisDict.

    This class uses the Hypothesis library to perform fuzz testing on
    RedisDict instances. Through the generation of diverse inputs, edge cases, and randomized
    scenarios, this test suite aims to evaluate the correctness and resilience of the RedisDict
    implementation under various conditions. The goal is to cover a broad spectrum of potential
    interactions and behaviors, ensuring the implementation can handle complex and unforeseen
    situations.
    """


class TestPythonRedisDictWithHypothesis(_create_hypothesis_suite(PythonRedisDict, "test_with_fuzzing_python")):
    """
    A test suite employing Hypothesis for property-based testing of PythonRedisDict.
    """


class _FuzzPerson:
    def __init__(self, name, score):
        self.name = name
        self.score = score

    def encode(self) -> str:
        return "{}|{}".format(self.name, self.score)

    @classmethod
    def decode(cls, raw: str) -> '_FuzzPerson':
        name, score = raw.rsplit("|", 1)
        return cls(name, int(score))

    def __eq__(self, other):
        return isinstance(other, _FuzzPerson) and self.name == other.name and self.score == other.score


class _FuzzTag:
    def __init__(self, label):
        self.label = label

    def encode(self) -> str:
        return self.label

    @classmethod
    def decode(cls, raw: str) -> '_FuzzTag':
        return cls(raw)

    def __eq__(self, other):
        return isinstance(other, _FuzzTag) and self.label == other.label

    def __hash__(self):
        return hash((_FuzzTag, self.label))


_NESTED_EXTENDED_STRATEGY = st.recursive(
    st.one_of(
        st.none(),
        st.booleans(),
        st.integers(-1000, 1000),
        st.text(max_size=10),
        st.builds(_FuzzPerson, st.text(max_size=8), st.integers(-500, 500)),
        st.builds(_FuzzTag, st.text(max_size=8)),
    ),
    lambda children: st.one_of(
        st.lists(children, max_size=4),
        st.tuples(children, children),
        st.dictionaries(
            st.one_of(st.text(max_size=8), st.integers(-10, 10), st.sampled_from(["__type__", "value"])),
            children,
            max_size=4,
        ),
    ),
    max_leaves=12,
)


def _create_extended_hypothesis_suite(dict_cls, namespace):
    class _ExtendedHypothesisSuite(unittest.TestCase):
        @classmethod
        def setUpClass(cls):
            cls.r = dict_cls(namespace=namespace)
            cls.r.extends_type(_FuzzPerson)
            cls.r.extends_type(_FuzzTag)

        @classmethod
        def tearDownClass(cls):
            cls.r.clear()

        def setUp(self):
            self.r.clear()

        def tearDown(self):
            self.r.clear()

        @given(key=st.text(min_size=1, max_size=12), value=_NESTED_EXTENDED_STRATEGY)
        def test_set_get_nested_extended_types(self, key, value):
            """Arbitrary nested containers mixing instance-extended types, int keys, and '__type__' round-trip."""
            self.r[key] = value
            result = self.r[key]
            self.assertIs(type(result), type(value))
            self.assertEqual(result, value)

    return _ExtendedHypothesisSuite


class TestRedisDictExtendedWithHypothesis(
    _create_extended_hypothesis_suite(RedisDict, "test_with_fuzzing_ext")
):
    """Property-based fuzzing for per-instance extends_type inside nested containers on RedisDict."""


class TestPythonRedisDictExtendedWithHypothesis(
    _create_extended_hypothesis_suite(PythonRedisDict, "test_with_fuzzing_python_ext")
):
    """Property-based fuzzing for per-instance extends_type inside nested containers on PythonRedisDict."""


if __name__ == '__main__':
    unittest.main()
