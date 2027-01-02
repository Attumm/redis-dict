import json
import gzip
import time
import base64
import unittest

from datetime import datetime

from redis_dict import RedisDict


class Customer:
    """
    Smallest possible class to used showing the layout of a custom type class.
    Methods:
        encode
        decode
    """
    def __init__(self, name, age, address):
        self.name = name
        self.age = age
        self.address = address

    def encode(self) -> str:
        return json.dumps(self.__dict__)

    @classmethod
    def decode(cls, encoded_str: str) -> 'Customer':
        return cls(**json.loads(encoded_str))


class BaseRedisDictTest(unittest.TestCase):
    def setUp(self):
        self.redis_dict = RedisDict()
        self.redis_dict_seperator = ":"

    def tearDown(self):
        self.redis_dict.clear()
        new_types = [
            'Customer',
            'GzippedDict',
            'Person',
            'CompressedString',
            'EncryptedStringClassBased',
            'EncryptedRot13String',
            'EncryptedString',
        ]
        for extend_type in new_types:
            self.redis_dict.encoding_registry.pop(extend_type, None)
            self.redis_dict.decoding_registry.pop(extend_type, None)

    def helper_get_redis_internal_value(self, key):
        sep = self.redis_dict_seperator
        redis_dict = self.redis_dict

        stored_in_redis_as = redis_dict.redis.get(redis_dict._format_key(key))
        internal_result_type, internal_result_value = stored_in_redis_as.split(sep, 1)
        return internal_result_type, internal_result_value


class TestRedisDictExtendTypesDefault(BaseRedisDictTest):

    def test_customer_encoding_and_decoding(self):
        """Test adding Customer type and test if encoding and decoding works."""
        redis_dict = self.redis_dict
        redis_dict.extends_type(Customer)
        key = "customer1"
        expected_type = Customer.__name__
        expected_customer = Customer("John Doe1", 31, "1234 Main St")

        redis_dict[key] = expected_customer

        internal_result_type, internal_result_value = self.helper_get_redis_internal_value(key)

        self.assertEqual(internal_result_type, expected_type)
        self.assertEqual(json.loads(internal_result_value), expected_customer.__dict__)

        result = redis_dict[key]

        self.assertIsInstance(result, Customer)
        self.assertEqual(result.address, expected_customer.address)

    def test_customer_encoding_decoding_should_remain_equal(self):
        """Test adding Customer type and test if encoding and decoding results in the same value"""
        redis_dict = self.redis_dict
        redis_dict.extends_type(Customer)

        key1 = "customer1"
        key2 = "customer2"
        expected_customer = Customer("Jane Smith1", 27, "4567 Elm St")

        redis_dict[key1] = expected_customer
        redis_dict[key2] = redis_dict[key1]

        result_one = redis_dict[key1]
        result_two = redis_dict[key2]
        self.assertEqual(result_one.name, result_two.name)

        self.assertEqual(result_two.name, expected_customer.name)
        self.assertEqual(result_two.age, expected_customer.age)
        self.assertEqual(result_two.address, expected_customer.address)


class Person:
    def __init__(self, name, age, address):
        self.name = name
        self.age = age
        self.address = address

    def __eq__(self, other):
        if not isinstance(other, Person):
            return False
        return self.__dict__ == other.__dict__

    def __repr__(self):
        return f"Person(name='{self.name}', age={self.age}, address='{self.address}')"


def person_encode(obj):
    return json.dumps(obj.__dict__)


def person_decode(json_str):
    return Person(**json.loads(json_str))


class TestRedisDictExtendTypesEncodeDecodeFunctionsProvided(BaseRedisDictTest):

    def test_person_encoding_and_decoding(self):
        """Test adding Person type and test if encoding and decoding works."""
        redis_dict = self.redis_dict
        redis_dict.extends_type(Person, person_encode, person_decode)
        key = "person1"
        expected_type = Person.__name__
        expected_person = Person("John Doe", 30, "123 Main St")

        redis_dict[key] = expected_person

        internal_result_type, internal_result_value = self.helper_get_redis_internal_value(key)

        self.assertEqual(internal_result_type, expected_type)
        self.assertEqual(json.loads(internal_result_value), expected_person.__dict__)

        result = redis_dict[key]

        self.assertIsInstance(result, Person)
        self.assertEqual(result, expected_person)

    def test_person_encoding_decoding_should_remain_equal(self):
        """Test adding Person type and test if encoding and decoding results in the same value"""
        redis_dict = self.redis_dict
        redis_dict.extends_type(Person, person_encode, person_decode)

        key1 = "person1"
        key2 = "person2"
        expected_person = Person("Jane Smith", 25, "456 Elm St")

        redis_dict[key1] = expected_person
        redis_dict[key2] = redis_dict[key1]

        result_one = redis_dict[key1]
        result_two = redis_dict[key2]

        self.assertEqual(result_one, expected_person)
        self.assertEqual(result_one, result_two)

        self.assertEqual(result_two.name, expected_person.name)
        self.assertEqual(result_two.age, expected_person.age)
        self.assertEqual(result_two.address, expected_person.address)


class EncryptedRot13String(str):
    """
    A class that behaves exactly like a string but has a distinct type for redis-dict encoding and decoding.

    This class will allow for encoding and decoding with ROT13. Demonstrating the serialization.
    https://en.wikipedia.org/wiki/ROT13

    This class inherits from the built-in str class, automatically providing all
    string functionality. The only difference is its class name, which allows for
    type checking of "EncryptedRot13String" strings. Used to encode and decode for storage.

    Usage:
    >>> normal_string = "Hello, World!"
    >>> encrypted_string = EncryptedRot13String("Hello, World!")
    >>> assert normal_string == encrypted_string
    >>> assert type(encrypted_string) == EncryptedRot13String
    >>> assert isinstance(encrypted_string, str)
    """
    pass


def rot13(s):
    """
    Applies the ROT13 substitution cipher to the input string.

    ROT13 is a simple letter substitution cipher that replaces a letter with
    the 13th letter after it in the alphabet. It's often described as the
    "bubble sort" of encryption due to its simplicity and reversibility.

    This implementation is for testing purposes and should not be used
    for actual data encryption.

    Example:
        >>> rot13("Hello, World!")
        "uryyb, jbeyq!"
        >>> rot13("uryyb, jbeyq!")
        "hello, world!"

    For more information:
        https://en.wikipedia.org/wiki/ROT13
    """
    return ''.join([chr((ord(c) - 97 + 13) % 26 + 97) if c.isalpha() else c for c in s.lower()])


def rot13_encode(encrypted_rot13_str: EncryptedRot13String):
    """
    Example of encoding function for redis-dict extended types.

    Encodes an EncryptedRot13String to encoded string for storage on redis.

    Converts the input to a string using ROT13 encoding.

    Args:
        encrypted_rot13_str (Any): The EncryptedRot13String to be encoded.

    Returns:
        str: The ROT13 encoded string representation of the input.

    """
    return rot13(encrypted_rot13_str)


def rot13_decode(encoded_string: str) -> 'EncryptedRot13String':
    """
    Example of decoding function for redis-dict extended types.

    Decodes a ROT13 encoded string back to an EncryptedRot13String object.

    It converts a ROT13 encoded string back to an EncryptedRot13String object.

    Args:
        encoded_string (str): The ROT13 encoded string to be decoded.

    Returns:
        EncryptedRot13String: An instance of EncryptedRot13String containing the decoded string.
    """
    decoded_string = rot13(encoded_string)
    return EncryptedRot13String(decoded_string)


class TestRedisDictExtendTypesEncodingDecoding(BaseRedisDictTest):

    def test_encrypted_string_encoding_and_decoding(self):
        """Test adding new type and test if encoding and decoding works."""
        redis_dict = self.redis_dict
        redis_dict.extends_type(EncryptedRot13String, rot13_encode, rot13_decode)
        key = "foo"
        expected_type = EncryptedRot13String.__name__
        expected = "foobar"
        encoded_expected = rot13(expected)

        # Store string that should be encoded using Rot13
        redis_dict[key] = EncryptedRot13String(expected)

        # Assert the stored string is correctly stored encoded with Rot13
        internal_result_type, internal_result_value = self.helper_get_redis_internal_value(key)

        self.assertNotEqual(internal_result_value, expected)
        self.assertEqual(internal_result_type, expected_type)
        self.assertEqual(internal_result_value, encoded_expected)

        # Assert the result from getting the value is decoding correctly
        result = redis_dict[key]
        self.assertNotEqual(encoded_expected, expected)
        self.assertIsInstance(result, EncryptedRot13String)
        self.assertEqual(result, expected)

    def test_encoding_decoding_should_remain_equal(self):
        """Test adding new type and test if encoding and decoding results in the same value"""
        redis_dict = RedisDict()
        redis_dict.extends_type(EncryptedRot13String, rot13_encode, rot13_decode)

        key = "foo"
        key2 = "bar"
        expected = "foobar"

        redis_dict[key] = EncryptedRot13String(expected)

        # Decodes the value, And stores the value encoded. Seamless usage of new type.
        redis_dict[key2] = redis_dict[key]

        result_one = redis_dict[key]
        result_two = redis_dict[key2]

        # Assert the single encoded decoded value is the same as double encoding decoded value.
        self.assertEqual(result_one, EncryptedRot13String(expected))
        self.assertEqual(result_one, result_two)

        self.assertEqual(result_two, expected)


class TestRedisDictExtendTypesFuncsAndMethods(BaseRedisDictTest):

    def test_datetime_encoding_and_decoding_with_method_names(self):
        """Test extending RedisDict with datetime using method names."""
        redis_dict = self.redis_dict
        redis_dict.extends_type(datetime, encoding_method_name="isoformat", decoding_method_name="fromisoformat")
        key = "now"
        expected = datetime(2024, 10, 15, 12, 35, 43, 842438)
        expected_type = datetime.__name__

        # Store datetime
        redis_dict[key] = expected

        # Assert the stored datetime is correctly encoded
        internal_result_type, internal_result_value = self.helper_get_redis_internal_value(key)

        self.assertEqual(internal_result_type, expected_type)
        self.assertEqual(internal_result_value, expected.isoformat())

        # Assert the result from getting the value is decoding correctly
        result = redis_dict[key]
        self.assertIsInstance(result, datetime)
        self.assertEqual(result, expected)

    def test_datetime_encoding_and_decoding_with_functions(self):
        """Test extending RedisDict with datetime using explicit functions."""
        redis_dict = self.redis_dict
        redis_dict.extends_type(datetime, datetime.isoformat, datetime.fromisoformat)
        key = "now"
        expected = datetime(2024, 10, 14, 18, 41, 53, 493775)
        expected_type = datetime.__name__

        # Store datetime
        redis_dict[key] = expected

        # Assert the stored datetime is correctly encoded
        internal_result_type, internal_result_value = self.helper_get_redis_internal_value(key)

        self.assertEqual(internal_result_type, expected_type)
        self.assertEqual(internal_result_value, expected.isoformat())

        # Assert the result from getting the value is decoding correctly
        result = redis_dict[key]
        self.assertIsInstance(result, datetime)
        self.assertEqual(result, expected)

        # Assert the RedisDict representation
        self.assertEqual(str(redis_dict), str({key: expected}))


class GzippedDict:
    """
    A class that can encode its attributes to a compressed string and decode from a compressed string,
    optimized for the fastest possible gzipping.

    Methods:
        encode: Compresses and encodes the object's attributes to a base64 string using the fastest settings.
        decode: Creates a new object from a compressed and encoded base64 string.
    """

    def __init__(self, name, age, address):
        self.name = name
        self.age = age
        self.address = address

    def encode(self) -> str:
        """
        Encodes the object's attributes to a compressed base64 string using the fastest possible settings.

        Returns:
            str: A base64 encoded string of the compressed object attributes.
        """
        json_data = json.dumps(self.__dict__, separators=(',', ':'))
        compressed_data = gzip.compress(json_data.encode('utf-8'), compresslevel=1)
        return base64.b64encode(compressed_data).decode('ascii')

    @classmethod
    def decode(cls, encoded_str: str) -> 'GzippedDict':
        """
        Creates a new object from a compressed and encoded base64 string.

        Args:
            encoded_str (str): A base64 encoded string of compressed object attributes.

        Returns:
            GzippedDict: A new instance of the class with decoded attributes.
        """
        json_data = gzip.decompress(base64.b64decode(encoded_str)).decode('utf-8')
        attributes = json.loads(json_data)
        return cls(**attributes)


class TestRedisDictExtendTypesGzipped(BaseRedisDictTest):

    def test_gzipped_dict_encoding_and_decoding(self):
        """Test adding new type and test if encoding and decoding works."""
        self.redis_dict.extends_type(GzippedDict)

        redis_dict = self.redis_dict
        key = "person"
        expected = GzippedDict("John Doe", 30, "123 Main St, Anytown, USA 12345")
        expected_type = GzippedDict.__name__

        # Store GzippedDict that should be encoded
        redis_dict[key] = expected

        # Assert the stored value is correctly encoded
        internal_result_type, internal_result_value = self.helper_get_redis_internal_value(key)

        self.assertNotEqual(internal_result_value, expected.__dict__)
        self.assertEqual(internal_result_type, expected_type)
        self.assertIsInstance(internal_result_value, str)

        # Assert the result from getting the value is decoding correctly
        result = redis_dict[key]
        self.assertIsInstance(result, GzippedDict)
        self.assertDictEqual(result.__dict__, expected.__dict__)

    def test_encoding_decoding_should_remain_equal(self):
        """Test adding new type and test if encoding and decoding results in the same value"""
        redis_dict = self.redis_dict
        self.redis_dict.extends_type(GzippedDict)

        key = "person1"
        key2 = "person2"
        expected = GzippedDict("Jane Doe", 28, "456 Elm St, Othertown, USA 67890")

        redis_dict[key] = expected

        # Decodes the value, And stores the value encoded. Seamless usage of new type.
        redis_dict[key2] = redis_dict[key]

        result_one = redis_dict[key]
        result_two = redis_dict[key2]

        # Assert the single encoded decoded value is the same as double encoding decoded value.
        self.assertDictEqual(result_one.__dict__, expected.__dict__)
        self.assertDictEqual(result_one.__dict__, result_two.__dict__)
        self.assertEqual(result_one.name, expected.name)


class CompressedString(str):
    """
    A string subclass that provides methods for encoding (compressing) and decoding (decompressing) its content.

    Methods:
        encode: Compresses the string content and returns a base64 encoded string.
        decode: Creates a new CompressedString instance from a compressed and encoded base64 string.
    """

    def compress(self) -> str:
        """
        Compresses the string content and returns a base64 encoded string.

        Returns:
            str: A base64 encoded string of the compressed content.
        """
        compressed_data = gzip.compress(self.encode('utf-8'), compresslevel=1)
        return base64.b64encode(compressed_data).decode('ascii')

    @classmethod
    def decompress(cls, compressed_str: str) -> 'CompressedString':
        """
        Creates a new CompressedString instance from a compressed and encoded base64 string.

        Args:
            compressed_str (str): A base64 encoded string of compressed content.

        Returns:
            CompressedString: A new instance of the class with decompressed content.
        """
        decompressed_data = gzip.decompress(base64.b64decode(compressed_str)).decode('utf-8')
        return cls(decompressed_data)


class TestRedisDictExtendTypesCompressed(BaseRedisDictTest):

    def test_compressed_string_encoding_and_decoding(self):
        """Test adding new type and test if encoding and decoding works."""
        redis_dict = self.redis_dict
        redis_dict.extends_type(CompressedString,encoding_method_name='compress', decoding_method_name='decompress')
        key = "message"
        expected = CompressedString("This is a test message that will be compressed and stored in Redis.")
        expected_type = CompressedString.__name__

        # Store CompressedString that should be encoded
        redis_dict[key] = expected

        # Assert the stored value is correctly encoded
        internal_result_type, internal_result_value = self.helper_get_redis_internal_value(key)

        self.assertNotEqual(internal_result_value, expected)
        self.assertEqual(internal_result_type, expected_type)
        self.assertIsInstance(internal_result_value, str)

        # Assert the result from getting the value is decoding correctly
        result = redis_dict[key]
        self.assertIsInstance(result, CompressedString)
        self.assertEqual(result, expected)

    def test_encoding_decoding_should_remain_equal(self):
        """Test adding new type and test if encoding and decoding results in the same value"""
        redis_dict = self.redis_dict
        redis_dict.extends_type(CompressedString, encoding_method_name='compress', decoding_method_name='decompress')

        key = "message1"
        key2 = "message2"
        expected = CompressedString("Another test message to ensure consistent encoding and decoding.")

        redis_dict[key] = expected

        # Decodes the value, And stores the value encoded. Seamless usage of new type.
        redis_dict[key2] = redis_dict[key]

        result_one = redis_dict[key]
        result_two = redis_dict[key2]

        # Assert the single encoded decoded value is the same as double encoding decoded value.
        self.assertEqual(result_one, expected)
        self.assertEqual(result_one, result_two)
        self.assertEqual(result_one[:10], expected[:10])

    def test_compression_size_reduction(self):
        """Test that compression significantly reduces the size of stored data"""
        redis_dict = self.redis_dict
        redis_dict.extends_type(CompressedString, encoding_method_name='compress', decoding_method_name='decompress')
        key = "large_message"

        # Create a large string with some repetitive content to ensure good compression
        large_string = "This is a test message. " * 1000 + "Some unique content to mix things up."
        expected = CompressedString(large_string)

        # Store the large CompressedString
        redis_dict[key] = expected

        # Get the internal (compressed) value
        internal_result_type, internal_result_value = self.helper_get_redis_internal_value(key)

        # Calculate sizes
        original_size = len(large_string)
        compressed_size = len(internal_result_value)

        # Print sizes for information (optional)
        print(f"Original size: {original_size} bytes")
        print(f"Compressed size: {compressed_size} bytes")
        print(f"Compression ratio: {compressed_size / original_size:.2f}")

        # Assert that compression achieved significant size reduction
        self.assertLess(compressed_size, original_size * 0.5, "Compression should reduce size by at least 50%")

        # Verify that we can still recover the original string
        decoded = redis_dict[key]
        self.assertEqual(decoded, expected)
        self.assertEqual(len(decoded), original_size)

    def test_compression_timing_comparison(self):
            """Compare timing of operations between compressed and uncompressed strings"""
            redis_dict = self.redis_dict
            redis_dict.extends_type(CompressedString, encoding_method_name='compress', decoding_method_name='decompress')

            key_compressed = "compressed"
            key = "regular"

            # Create a large string with some repetitive content
            large_string = "This is a test message. " * 1000 + "Some unique content to mix things up."
            compressed_string = CompressedString(large_string)

            # Timing for setting compressed string
            start_time = time.time()
            redis_dict[key_compressed] = compressed_string
            compressed_set_time = time.time() - start_time

            # Timing for setting regular string
            start_time = time.time()
            redis_dict[key] = large_string
            regular_set_time = time.time() - start_time

            # Timing for getting compressed string
            start_time = time.time()
            _ = redis_dict[key_compressed]
            compressed_get_time = time.time() - start_time

            # Timing for getting regular string
            start_time = time.time()
            _ = redis_dict[key]
            regular_get_time = time.time() - start_time

            # Print timing results
            print(f"Compressed string set time: {compressed_set_time:.6f} seconds")
            print(f"Regular string set time: {regular_set_time:.6f} seconds")
            print(f"Compressed string get time: {compressed_get_time:.6f} seconds")
            print(f"Regular string get time: {regular_get_time:.6f} seconds")


class TestNewTypeComplianceFailures(BaseRedisDictTest):
    def test_missing_encode_method(self):
        class MissingEncodeMethod:
            @classmethod
            def decode(cls, value):
                pass

        with self.assertRaises(NotImplementedError) as context:
            self.redis_dict.new_type_compliance(MissingEncodeMethod, encode_method_name="encode",
                                                decode_method_name="decode")

        self.assertTrue(
            "Class MissingEncodeMethod does not implement the required encode method" in str(context.exception))

    def test_missing_decode_method(self):
        class MissingDecodeMethod:
            @classmethod
            def encode(cls):
                pass

        with self.assertRaises(NotImplementedError) as context:
            self.redis_dict.new_type_compliance(MissingDecodeMethod, encode_method_name="encode",
                                                decode_method_name="decode")

        self.assertTrue(
            "Class MissingDecodeMethod does not implement the required decode class method" in str(context.exception))

    def test_non_callable_encode_method(self):
        class NonCallableEncodeMethod:
            encode = "not a method"

            @classmethod
            def decode(cls, value):
                pass

        with self.assertRaises(NotImplementedError) as context:
            self.redis_dict.new_type_compliance(NonCallableEncodeMethod, encode_method_name="encode",
                                                decode_method_name="decode")

        self.assertTrue(
            "Class NonCallableEncodeMethod does not implement the required encode method" in str(context.exception))

    def test_non_callable_decode_method(self):
        class NonCallableDecodeMethod:
            @classmethod
            def encode(cls):
                pass

            decode = "not a method"

        with self.assertRaises(NotImplementedError) as context:
            self.redis_dict.new_type_compliance(NonCallableDecodeMethod, encode_method_name="encode",
                                                decode_method_name="decode")

        self.assertTrue("Class NonCallableDecodeMethod does not implement the required decode class method" in str(
            context.exception))


class TestRedisDictExtendTypesInstanceIsolation(BaseRedisDictTest):
    def test_extends_type_does_not_leak_across_instances_or_global_registry(self):
        """Registering a custom type on one RedisDict must not mutate another instance or class defaults."""
        from redis_dict import PythonRedisDict

        dict_one = RedisDict(namespace="ext_iso_one")
        dict_two = RedisDict(namespace="ext_iso_two")
        py_dict = PythonRedisDict(namespace="ext_iso_py")
        self.addCleanup(dict_one.clear)
        self.addCleanup(dict_two.clear)
        self.addCleanup(py_dict.clear)
        self.addCleanup(lambda: RedisDict.encoding_registry.pop("Customer", None))
        self.addCleanup(lambda: RedisDict.decoding_registry.pop("Customer", None))

        dict_one.extends_type(Customer)

        self.assertIn("Customer", dict_one.encoding_registry)
        self.assertIn("Customer", dict_one.decoding_registry)
        self.assertNotIn("Customer", dict_two.encoding_registry)
        self.assertNotIn("Customer", dict_two.decoding_registry)
        self.assertNotIn("Customer", py_dict.encoding_registry)
        self.assertNotIn("Customer", py_dict.decoding_registry)
        self.assertNotIn("Customer", RedisDict.encoding_registry)
        self.assertNotIn("Customer", RedisDict.decoding_registry)

    def test_instances_support_independent_encoders_for_same_type(self):
        """Two RedisDict instances can register distinct encode/decode functions for the same class."""
        dict_json = RedisDict(namespace="ext_enc_json")
        dict_pipe = RedisDict(namespace="ext_enc_pipe")
        self.addCleanup(dict_json.clear)
        self.addCleanup(dict_pipe.clear)
        self.addCleanup(lambda: RedisDict.encoding_registry.pop("Person", None))
        self.addCleanup(lambda: RedisDict.decoding_registry.pop("Person", None))

        def pipe_encode(obj):
            return "{}|{}|{}".format(obj.name, obj.age, obj.address)

        def pipe_decode(raw):
            name, age, address = raw.split("|", 2)
            return Person(name, int(age), address)

        dict_json.extends_type(Person, person_encode, person_decode)
        dict_pipe.extends_type(Person, pipe_encode, pipe_decode)

        alice = Person("Alice", 30, "Wonderland")
        bob = Person("Bob", 40, "Builder")

        dict_json["p"] = alice
        dict_pipe["p"] = bob

        raw_json = dict_json.redis.get(dict_json._format_key("p"))
        raw_pipe = dict_pipe.redis.get(dict_pipe._format_key("p"))
        self.assertEqual(raw_json, "Person:" + person_encode(alice))
        self.assertEqual(raw_pipe, "Person:Bob|40|Builder")

        self.assertEqual(dict_json["p"], alice)
        self.assertEqual(dict_pipe["p"], bob)


class HashableTag:
    def __init__(self, label):
        self.label = label

    def encode(self) -> str:
        return self.label

    @classmethod
    def decode(cls, raw: str) -> 'HashableTag':
        return cls(raw)

    def __eq__(self, other):
        return isinstance(other, HashableTag) and self.label == other.label

    def __hash__(self):
        return hash((HashableTag, self.label))


class Department:
    def __init__(self, title, lead, members):
        self.title = title
        self.lead = lead
        self.members = members

    def encode(self) -> str:
        from redis_dict import RedisDictJSONEncoder

        return json.dumps(
            {"title": self.title, "lead": self.lead, "members": self.members},
            cls=RedisDictJSONEncoder,
        )

    @classmethod
    def decode(cls, raw: str) -> 'Department':
        from redis_dict import RedisDictJSONDecoder

        data = json.loads(raw, cls=RedisDictJSONDecoder)
        return cls(data["title"], data["lead"], data["members"])

    def __eq__(self, other):
        return (
            isinstance(other, Department)
            and self.title == other.title
            and self.lead == other.lead
            and self.members == other.members
        )


def _pipe_person_encode(obj):
    return "{}|{}|{}".format(obj.name, obj.age, obj.address)


def _pipe_person_decode(raw):
    name, age, address = raw.split("|", 2)
    return Person(name, int(age), address)


class TestRedisDictExtendTypesNestedContainers(unittest.TestCase):
    def setUp(self):
        self.dic = RedisDict(namespace="ext_nested_happy")

    def tearDown(self):
        self.dic.clear()

    def test_nested_list_with_extended_type_happy_path(self):
        """Happy path: custom Person class round-trips inside a list."""
        self.dic.extends_type(Person, person_encode, person_decode)
        expected = [Person("Alice", 30, "Wonderland"), Person("Bob", 40, "Builder")]
        value = expected

        self.dic["team"] = value
        result = self.dic["team"]

        self.assertIs(type(result), list)
        self.assertIsInstance(result[0], Person)
        self.assertEqual(result, expected)

    def test_nested_dict_with_extended_type_happy_path(self):
        """Single variation: custom Person class round-trips inside a dict."""
        self.dic.extends_type(Person, person_encode, person_decode)
        expected = {"lead": Person("Alice", 30, "Wonderland")}
        value = expected

        self.dic["lead_map"] = value
        result = self.dic["lead_map"]

        self.assertIs(type(result), dict)
        self.assertIsInstance(result["lead"], Person)
        self.assertEqual(result, expected)

    def test_nested_extended_type_with_custom_method_names(self):
        """Single variation: extends_type with custom method names works inside nested containers."""
        self.dic.extends_type(
            CompressedString,
            encoding_method_name="compress",
            decoding_method_name="decompress",
        )
        expected = {"messages": [CompressedString("nested compressed payload")]}
        value = expected

        self.dic["payload"] = value
        result = self.dic["payload"]

        self.assertIs(type(result["messages"][0]), CompressedString)
        self.assertEqual(result, expected)

    def test_double_round_trip_nested_extended_type_remains_equal(self):
        """Single variation: copying a decoded nested container into a second key preserves type and value."""
        self.dic.extends_type(Person, person_encode, person_decode)
        expected = {"members": [Person("Jane", 27, "4567 Elm St")]}
        self.dic["k1"] = expected

        self.dic["k2"] = self.dic["k1"]
        result = self.dic["k2"]

        self.assertIsInstance(result["members"][0], Person)
        self.assertEqual(result, expected)

    def test_all_seven_containers_and_stdlib_types_round_trip_with_extended_types(self):
        """Combined containers: list, dict, tuple, set, frozenset, OrderedDict, defaultdict, and stdlib types."""
        from collections import OrderedDict, defaultdict
        from datetime import date, time as dt_time, timedelta
        from decimal import Decimal
        from uuid import UUID

        self.dic.extends_type(Person, person_encode, person_decode)
        self.dic.extends_type(HashableTag)
        alice = Person("Alice", 30, "Wonderland")
        bob = Person("Bob", 40, "Builder")
        vip = HashableTag("vip")
        stamp = datetime(2025, 1, 2, 3, 4, 5)
        uid = UUID("12345678-1234-5678-1234-567812345678")

        cases = [
            (
                "list",
                [alice, stamp, date(2025, 1, 2), dt_time(3, 4, 5), timedelta(seconds=9), Decimal("1.5"), b"hi", uid],
            ),
            ("dict", {"leader": alice, "members": [bob], "tags": (vip,), "at": stamp}),
            ("tuple", (alice, 42, [bob])),
            ("set", {vip, HashableTag("core")}),
            ("frozenset", frozenset({vip, HashableTag("core")})),
            ("ordered_dict", OrderedDict([("z", alice), ("a", bob)])),
            ("default_dict", defaultdict(type(None), {"lead": alice})),
        ]
        for key, expected in cases:
            with self.subTest(container=key):
                self.dic[key] = expected
                result = self.dic[key]
                self.assertIs(type(result), type(expected))
                self.assertEqual(result, expected)

    def test_python_redis_dict_nested_extended_types_across_mapping_methods(self):
        """PythonRedisDict parity: nested extended types round-trip across [], setdefault, to_dict, and pop."""
        from redis_dict import PythonRedisDict

        py_dict = PythonRedisDict(namespace="ext_nested_py_parity")
        self.addCleanup(py_dict.clear)
        py_dict.extends_type(Person, person_encode, person_decode)

        alice = Person("Alice", 30, "Wonderland")
        bob = Person("Bob", 40, "Builder")
        py_dict["team"] = [alice]
        defaulted = py_dict.setdefault("backup", {"lead": (bob,)})

        self.assertEqual(defaulted, {"lead": (bob,)})
        self.assertEqual(py_dict.to_dict(), {"team": [alice], "backup": {"lead": (bob,)}})
        self.assertEqual(py_dict.pop("team"), [alice])

    def test_nested_containers_isolate_distinct_instance_encoders_without_global_leak(self):
        """Instance isolation: distinct Person codecs stay isolated inside nested JSON and off global registries."""
        dict_json = RedisDict(namespace="ext_nested_iso_json")
        dict_pipe = RedisDict(namespace="ext_nested_iso_pipe")
        dict_plain = RedisDict(namespace="ext_nested_iso_plain")
        reader_plain = RedisDict(namespace="ext_nested_iso_json")
        self.addCleanup(dict_json.clear)
        self.addCleanup(dict_pipe.clear)
        self.addCleanup(dict_plain.clear)

        dict_json.extends_type(Person, person_encode, person_decode)
        dict_pipe.extends_type(Person, _pipe_person_encode, _pipe_person_decode)

        alice = Person("Alice", 30, "Wonderland")
        bob = Person("Bob", 40, "Builder")
        expected = {"team": [alice, (bob,)]}

        dict_json["top_person"] = alice
        dict_json["roster"] = expected
        dict_pipe["roster"] = expected

        self.assertEqual(dict_json["roster"], expected)
        self.assertEqual(dict_pipe["roster"], expected)
        self.assertIn("Alice|30|Wonderland", dict_pipe.redis.get(dict_pipe._format_key("roster")))
        self.assertEqual(reader_plain["top_person"], person_encode(alice))
        self.assertEqual(
            reader_plain["roster"]["team"][0],
            {"__type__": "Person", "value": person_encode(alice)},
        )
        with self.assertRaisesRegex(TypeError, "Person is not JSON serializable"):
            dict_plain["roster"] = expected
        self.assertNotIn("Person", RedisDict.encoding_registry)
        self.assertNotIn("Person", RedisDict.decoding_registry)

    def test_custom_inside_custom_composition_uses_calling_instance_registries(self):
        """Custom-inside-custom: Department using RedisDictJSONEncoder/Decoder inherits the instance's Person codec."""
        self.dic.extends_type(Person, _pipe_person_encode, _pipe_person_decode)
        self.dic.extends_type(Department)

        expected = Department(
            "Engineering",
            Person("Alice", 30, "Wonderland"),
            [Person("Bob", 40, "Builder")],
        )
        self.dic["dept"] = expected
        self.dic["nested_dept"] = {"org": (expected,)}

        self.assertEqual(self.dic["dept"], expected)
        self.assertEqual(self.dic["nested_dept"], {"org": (expected,)})
        self.assertIn("Alice|30|Wonderland", self.dic.redis.get(self.dic._format_key("dept")))


class TestRedisDictExtendTypesNestedBoundaries(unittest.TestCase):
    def setUp(self):
        self.dic = RedisDict(namespace="ext_nested_bounds")

    def tearDown(self):
        self.dic.clear()

    def test_empty_nested_containers_preserve_exact_types(self):
        """Boundary: empty list, dict, tuple, set, frozenset, OrderedDict, and defaultdict keep exact types at depth 2."""
        from collections import OrderedDict, defaultdict

        expected = {
            "list": [],
            "dict": {},
            "tuple": (),
            "set": set(),
            "frozenset": frozenset(),
            "ordered": OrderedDict(),
            "default": defaultdict(type(None)),
        }
        self.dic["empty"] = expected
        result = self.dic["empty"]

        for key, exp_val in expected.items():
            with self.subTest(container=key):
                self.assertIs(type(result[key]), type(exp_val))
                self.assertEqual(result[key], exp_val)

    def test_top_level_plain_ordered_dict_keeps_compact_wire_format(self):
        """Boundary: plain top-level OrderedDict keeps 'OrderedDict:[[\"b\", 1], [\"a\", 2]]' wire format."""
        from collections import OrderedDict

        expected = OrderedDict([("b", 1), ("a", 2)])
        self.dic["plain_ordered"] = expected

        raw = self.dic.redis.get(self.dic._format_key("plain_ordered"))
        result = self.dic["plain_ordered"]

        self.assertEqual(raw, 'OrderedDict:[["b", 1], ["a", 2]]')
        self.assertIs(type(result), OrderedDict)
        self.assertEqual(list(result.items()), [("b", 1), ("a", 2)])

    def test_depth_two_ordered_dict_and_defaultdict_preserve_type_order_and_inner_tuples(self):
        """Boundary: depth >= 2 OrderedDict and defaultdict preserve exact type, key order, and inner tuples/sets."""
        from collections import OrderedDict, defaultdict

        self.dic.extends_type(Person, person_encode, person_decode)
        alice = Person("Alice", 30, "Wonderland")
        bob = Person("Bob", 40, "Builder")
        expected = {
            "ordered": OrderedDict([("z", (alice, bob)), ("a", frozenset({(1, 2)}))]),
            "defaults": defaultdict(type(None), {7: (alice,)}),
        }

        self.dic["depth2"] = expected
        result = self.dic["depth2"]

        self.assertIs(type(result["ordered"]), OrderedDict)
        self.assertEqual(list(result["ordered"].keys()), ["z", "a"])
        self.assertIs(type(result["ordered"]["z"]), tuple)
        self.assertIs(type(result["defaults"]), defaultdict)
        self.assertIs(type(result["defaults"][7]), tuple)
        self.assertEqual(result, expected)

    def test_subclasses_of_json_native_types_use_extends_type_at_depth_two(self):
        """Boundary: NamedTuple, IntEnum, list subclass, and str subclass use extends_type at depth >= 2."""
        from enum import IntEnum
        from typing import NamedTuple
        from redis_dict import RedisDictJSONDecoder, RedisDictJSONEncoder

        class Point(NamedTuple):
            x: int
            y: int

        class Priority(IntEnum):
            LOW = 1
            HIGH = 2

        class TaggedList(list):
            pass

        self.dic.extends_type(
            Point,
            encode=lambda p: "{},{}".format(p.x, p.y),
            decode=lambda s: Point(*map(int, s.split(","))),
        )
        self.dic.extends_type(
            Priority,
            encode=lambda p: str(int(p)),
            decode=lambda s: Priority(int(s)),
        )
        self.dic.extends_type(EncryptedRot13String, rot13_encode, rot13_decode)
        self.dic.extends_type(
            TaggedList,
            encode=lambda xs: json.dumps(list(xs), cls=RedisDictJSONEncoder),
            decode=lambda s: TaggedList(json.loads(s, cls=RedisDictJSONDecoder)),
        )

        expected = {
            "points": TaggedList([Point(3, 4)]),
            "priority": Priority.HIGH,
            "secret": EncryptedRot13String("secret"),
        }
        self.dic["nested"] = expected
        result = self.dic["nested"]

        self.assertIs(type(result["points"]), TaggedList)
        self.assertIs(type(result["points"][0]), Point)
        self.assertIs(type(result["priority"]), Priority)
        self.assertIs(type(result["secret"]), EncryptedRot13String)
        self.assertEqual(result, expected)

    def test_overriding_dict_via_extends_type_applies_nested_without_contaminating_defaultdict(self):
        """Boundary: extends_type(dict, ...) applies inside lists without corrupting top-level defaultdict."""
        from collections import defaultdict

        self.dic.extends_type(Person, person_encode, person_decode)
        self.dic.extends_type(dict, lambda d: "DICT:" + json.dumps(d), lambda s: json.loads(s[5:]))
        expected_dicts = [{"a": 1}, {"b": 2}]
        alice = Person("Alice", 30, "Wonderland")

        self.dic["dicts"] = expected_dicts
        self.dic["dd_int"] = defaultdict(type(None), {1: "a"})
        self.dic["dd_person"] = defaultdict(type(None), {"p": alice})

        self.assertIn("DICT:", self.dic.redis.get(self.dic._format_key("dicts")))
        self.assertEqual(self.dic["dicts"], expected_dicts)
        self.assertEqual(self.dic["dd_int"], defaultdict(type(None), {1: "a"}))
        self.assertEqual(self.dic["dd_person"], defaultdict(type(None), {"p": alice}))

    def test_overriding_list_via_extends_type_applies_nested_without_contaminating_tuple(self):
        """Boundary: extends_type(list, ...) applies nested without corrupting outer tuple."""
        self.dic.extends_type(Person, person_encode, person_decode)
        self.dic.extends_type(list, lambda xs: "LIST:" + json.dumps(xs), lambda s: json.loads(s[5:]))

        expected = (Person("Alice", 30, "Wonderland"), [10, 255])
        self.dic["tup"] = expected
        result = self.dic["tup"]

        self.assertIn("LIST:[10, 255]", self.dic.redis.get(self.dic._format_key("tup")))
        self.assertIs(type(result), tuple)
        self.assertEqual(result, expected)

    def test_overriding_int_via_extends_type_applies_inside_nested_containers(self):
        """Boundary: extends_type(int, ...) applies to integers inside nested lists and tuples."""
        self.dic.extends_type(int, lambda n: "hex:{:x}".format(n), lambda s: int(s[4:], 16))
        expected = [(10, 255)]

        self.dic["nums"] = expected
        result = self.dic["nums"]

        self.assertIn("hex:ff", self.dic.redis.get(self.dic._format_key("nums")))
        self.assertEqual(result, expected)

    def test_deeply_nested_dicts_and_lists_round_trip_without_python_tagger_stack_frames(self):
        """Boundary: iterative preparation supports deep dicts/lists (exceeding recursionlimit on Python 3.12+)."""
        import sys

        self.dic.extends_type(Person, person_encode, person_decode)
        target_depth = sys.getrecursionlimit() + 200 if sys.version_info >= (3, 12) else 500
        leaf = Person("Leaf", 1, "Bottom")

        nested_dict = leaf
        nested_list = leaf
        for _ in range(target_depth):
            nested_dict = {"k": nested_dict}
            nested_list = [nested_list]

        self.dic["deep_dict"] = nested_dict
        self.dic["deep_list"] = nested_list

        cur_dict = self.dic["deep_dict"]
        cur_list = self.dic["deep_list"]
        for _ in range(target_depth):
            cur_dict = cur_dict["k"]
            cur_list = cur_list[0]
        self.assertEqual(cur_dict, leaf)
        self.assertEqual(cur_list, leaf)


class TestRedisDictExtendTypesNestedEdgeCases(unittest.TestCase):
    def setUp(self):
        self.dic = RedisDict(namespace="ext_nested_edge")

    def tearDown(self):
        self.dic.clear()

    def test_hashable_extended_types_and_tuples_as_dict_keys_and_set_elements(self):
        """Edge case: hashable extended types and tuples of extended types keep exact key and element types."""
        from typing import NamedTuple

        class Point(NamedTuple):
            x: int
            y: int

        self.dic.extends_type(HashableTag)
        self.dic.extends_type(
            Point,
            encode=lambda p: "{},{}".format(p.x, p.y),
            decode=lambda s: Point(*map(int, s.split(","))),
        )

        expected = {
            HashableTag("primary"): {(HashableTag("a"), Point(1, 2))},
            (Point(3, 4), True): frozenset({HashableTag("frozen")}),
        }
        self.dic["graph"] = expected
        result = self.dic["graph"]

        self.assertEqual(result, expected)
        tuple_keys = [k for k in result if isinstance(k, tuple)]
        self.assertIs(type(tuple_keys[0][0]), Point)
        self.assertIs(type(tuple_keys[0][1]), bool)

    def test_coexisting_bool_int_none_and_str_dict_keys_preserve_exact_key_types(self):
        """Edge case: {'1', 1, 'false', False, None, 'None'} coexist in one dict without key type decay."""
        expected = {
            "1": "str_one",
            1: "int_one",
            "false": "str_false",
            False: "bool_false",
            None: "none_val",
            "None": "str_none",
        }
        self.dic["keys"] = expected
        result = self.dic["keys"]

        self.assertEqual(result, expected)
        self.assertEqual({(type(k), k) for k in result}, {(type(k), k) for k in expected})

    def test_literal_dunder_type_and_value_keys_round_trip_as_plain_dicts(self):
        """Edge case: user dicts containing literal '__type__' and 'value' keys never collide with type tags."""
        expected = {
            "exact_collision": {"__type__": "int", "value": "42"},
            "container_collision": {"__type__": "tuple", "value": [1, 2]},
            "only_type": {"__type__": "Person"},
            "three_keys": {"__type__": "int", "value": "42", "extra": True},
        }
        self.dic["collisions"] = expected
        result = self.dic["collisions"]

        self.assertEqual(result, expected)
        self.assertIs(type(result["exact_collision"]), dict)
        self.assertIs(type(result["container_collision"]), dict)

    def test_complex_nested_entry_does_not_poison_items_values_or_to_dict(self):
        """Edge case: storing nested extended types alongside scalars does not break items(), values(), or to_dict()."""
        self.dic.extends_type(HashableTag)
        expected = {
            "plain": "ok",
            "num": 42,
            "nested": {(HashableTag("a"), 1)},
        }
        for key, val in expected.items():
            self.dic[key] = val

        result = self.dic.to_dict()
        self.assertEqual(result, expected)
        self.assertEqual(dict(self.dic.items()), expected)

    def test_circular_reference_raises_value_error(self):
        """Edge case: circular container references raise ValueError before writing to Redis."""
        cycle = []
        cycle.append(cycle)

        with self.assertRaisesRegex(ValueError, "Circular reference detected"):
            self.dic["cycle"] = cycle
        self.assertNotIn("cycle", self.dic)

    def test_shared_diamond_dag_references_round_trip_cleanly(self):
        """Edge case: shared non-cyclic container references (diamond DAG) round-trip cleanly."""
        shared = (1, 2)
        shared_dict = {"leaf": shared}
        expected = {"a": shared_dict, "b": shared_dict}

        self.dic["dag"] = expected
        result = self.dic["dag"]

        self.assertEqual(result, expected)

    def test_direct_registry_dict_mutation_works_inside_nested_containers(self):
        """Edge case: mutating dic.encoding_registry/decoding_registry directly works at depth >= 2."""
        self.dic.encoding_registry["Person"] = _pipe_person_encode
        self.dic.decoding_registry["Person"] = _pipe_person_decode
        expected = [Person("Direct", 99, "Lane")]

        self.dic["direct"] = expected
        result = self.dic["direct"]

        self.assertEqual(result, expected)

    def test_instance_registries_create_zero_reference_cycles_on_scope_exit(self):
        """Resource invariant: dropping a RedisDict with gc disabled frees the instance without cyclic garbage."""
        import gc
        import weakref

        shared_redis = self.dic.redis
        gc_was_enabled = gc.isenabled()
        gc.collect()
        gc.disable()
        try:
            temp = RedisDict(namespace="ext_no_cycles", redis=shared_redis)
            temp.extends_type(Customer)
            ref = weakref.ref(temp)
            del temp
            self.assertIsNone(ref())
        finally:
            if gc_was_enabled:
                gc.enable()

    def test_concurrent_threads_and_asyncio_tasks_keep_instance_registries_isolated(self):
        """Concurrency: interleaved threads and asyncio tasks with different Person codecs never cross-talk."""
        import asyncio
        import threading

        dic_a = RedisDict(namespace="ext_conc_a")
        dic_b = RedisDict(namespace="ext_conc_b")
        self.addCleanup(dic_a.clear)
        self.addCleanup(dic_b.clear)
        dic_a.extends_type(Person, person_encode, person_decode)
        dic_b.extends_type(Person, _pipe_person_encode, _pipe_person_decode)
        errors = []

        def worker(target, name, needle):
            try:
                for idx in range(20):
                    payload = {"idx": idx, "members": [Person(name, idx, "Addr"), (Person(name, idx + 1, "Addr"),)]}
                    key = "k_{}".format(idx)
                    target[key] = payload
                    assert target[key] == payload
                    assert needle in target.redis.get(target._format_key(key))
            except Exception as exc:
                errors.append(exc)

        t1 = threading.Thread(target=worker, args=(dic_a, "Alice", '\\"name\\": \\"Alice\\"'))
        t2 = threading.Thread(target=worker, args=(dic_b, "Bob", "Bob|"))
        t1.start()
        t2.start()
        t1.join()
        t2.join()
        self.assertEqual(errors, [])

        async def async_check():
            async def task(target, name):
                for idx in range(10):
                    payload = [Person(name, idx, "Async")]
                    key = "a_{}".format(idx)
                    target[key] = payload
                    await asyncio.sleep(0)
                    self.assertEqual(target[key], payload)

            await asyncio.gather(task(dic_a, "Alice"), task(dic_b, "Bob"))

        asyncio.run(async_check())


class TestRedisDictExtendTypesNestedSecurity(unittest.TestCase):
    def setUp(self):
        self.dic = RedisDict(namespace="ext_nested_sec")

    def tearDown(self):
        self.dic.clear()

    def test_encrypted_rot13_str_subclass_never_leaks_plaintext_in_nested_values_or_keys(self):
        """Security: EncryptedRot13String(str) is encoded in lists, dict values, and dict keys without leaking."""
        self.dic.extends_type(EncryptedRot13String, rot13_encode, rot13_decode)
        expected = {
            EncryptedRot13String("secretkey"): [EncryptedRot13String("secretvalue")],
            "tuple_secret": (EncryptedRot13String("tuplesecret"),),
        }

        self.dic["vault"] = expected
        raw = self.dic.redis.get(self.dic._format_key("vault"))
        result = self.dic["vault"]

        self.assertNotIn("secretkey", raw)
        self.assertNotIn("secretvalue", raw)
        self.assertNotIn("tuplesecret", raw)
        self.assertEqual(result, expected)
        secret_keys = [k for k in result if k == "secretkey"]
        self.assertIs(type(secret_keys[0]), EncryptedRot13String)
        self.assertIs(type(result[EncryptedRot13String("secretkey")][0]), EncryptedRot13String)

    def test_unregistered_str_subclass_is_rejected_rather_than_silently_stripped_to_plaintext(self):
        """Security: an instance without EncryptedRot13String registered rejects nested instances instead of leaking."""
        with self.assertRaisesRegex(TypeError, "EncryptedRot13String is not JSON serializable"):
            self.dic["leak"] = [EncryptedRot13String("mustnotleak")]
        self.assertNotIn("leak", self.dic)

    def test_same_name_unregistered_class_cannot_transmute_into_registered_or_builtin_class(self):
        """Security: distinct classes colliding with registered or stdlib names (e.g. UUID) are rejected."""
        def make_token_class():
            class Token:
                def __init__(self, val):
                    self.val = val
            return Token

        TokenA = make_token_class()
        TokenB = make_token_class()
        self.dic.extends_type(TokenA, lambda t: t.val, lambda s: TokenA(s))

        with self.assertRaisesRegex(ValueError, "Token"):
            self.dic["top"] = TokenB("spoof")
        with self.assertRaisesRegex(TypeError, "Token is not JSON serializable"):
            self.dic["nested"] = {"tok": TokenB("spoof")}

        FakeUUID = type("UUID", (), {"__str__": lambda self: "12345678-1234-5678-1234-567812345678"})
        with self.assertRaisesRegex(ValueError, "UUID"):
            self.dic["fake_uuid_top"] = FakeUUID()
        with self.assertRaisesRegex(TypeError, "UUID is not JSON serializable"):
            self.dic["fake_uuid_nested"] = [FakeUUID()]

    def test_class_name_containing_key_delimiter_is_rejected_by_extends_type(self):
        """Security: class __name__ containing ':' is rejected upfront to prevent type-prefix spoofing."""
        BadClass = type(
            "Bad:Type",
            (),
            {"encode": lambda self: "x", "decode": classmethod(lambda cls, s: cls())},
        )

        with self.assertRaisesRegex(ValueError, "key_delimiter"):
            self.dic.extends_type(BadClass)

    def test_post_error_recovery_after_failed_nested_encode_and_decode(self):
        """Security & stability: failed custom encode and decode leave subsequent operations isolated and clean."""
        from redis_dict.type_management import encode_json

        class Boom:
            def encode(self) -> str:
                raise RuntimeError("encode boom")

            @classmethod
            def decode(cls, raw: str) -> 'Boom':
                raise RuntimeError("decode boom")

        self.dic.extends_type(Boom)
        self.dic.extends_type(Person, _pipe_person_encode, _pipe_person_decode)
        self.dic.redis.set(self.dic._format_key("corrupt"), 'list:[{"__type__": "Boom", "value": "bad"}]')

        with self.assertRaisesRegex(RuntimeError, "encode boom"):
            self.dic["bad"] = [Boom()]
        with self.assertRaisesRegex(RuntimeError, "decode boom"):
            _ = self.dic["corrupt"]

        expected = [Person("Alice", 30, "Wonderland")]
        self.dic["ok"] = expected
        self.assertEqual(self.dic["ok"], expected)

        with self.assertRaisesRegex(TypeError, "Person is not JSON serializable"):
            encode_json(expected)


class TestRedisDictExtendTypesNestedKnownLimitations(unittest.TestCase):
    def setUp(self):
        self.dic = RedisDict(namespace="ext_nested_limits")

    def tearDown(self):
        self.dic.clear()

    def test_nested_defaultdict_reconstructs_with_none_default_factory(self):
        """Known limitation: nested defaultdict preserves type and entries with default_factory=type(None)."""
        from collections import defaultdict

        source = defaultdict(int, {"count": 5})
        self.dic["dd"] = {"inner": source}

        result = self.dic["dd"]["inner"]

        self.assertIs(type(result), defaultdict)
        self.assertIs(result.default_factory, type(None))
        self.assertEqual(dict(result), {"count": 5})

    def test_in_place_nested_mutation_is_value_copy_and_nested_redis_dict_raises_type_error(self):
        """Known contract: mutating a loaded nested dict in place does not persist; nested RedisDict raises TypeError."""
        self.dic.extends_type(Person, person_encode, person_decode)
        self.dic["cfg"] = {"nested": {"count": 1, "lead": Person("Alice", 30, "Wonderland")}}

        transient = self.dic["cfg"]
        transient["nested"]["count"] = 99
        self.assertEqual(self.dic["cfg"]["nested"]["count"], 1)

        other = RedisDict(namespace="ext_nested_other_inst", redis=self.dic.redis)
        self.addCleanup(other.clear)
        with self.assertRaisesRegex(ValueError, "RedisDict"):
            self.dic["top_inst"] = other
        with self.assertRaisesRegex(TypeError, "RedisDict is not JSON serializable"):
            self.dic["nested_inst"] = [other]


class TestRedisDictExtendTypesExhaustiveMatrix(unittest.TestCase):
    def setUp(self):
        self.dic = RedisDict(namespace="ext_nested_matrix")

    def tearDown(self):
        self.dic.clear()

    def test_extends_type_default_and_single_encode_or_decode_override_in_nested_containers(self):
        """Happy & partial overrides: 1-arg extends_type(Customer) and encode-only / decode-only overrides work nested."""
        dic_default = RedisDict(namespace="ext_mat_def", redis=self.dic.redis)
        dic_enc_only = RedisDict(namespace="ext_mat_enc", redis=self.dic.redis)
        dic_dec_only = RedisDict(namespace="ext_mat_dec", redis=self.dic.redis)
        self.addCleanup(dic_default.clear)
        self.addCleanup(dic_enc_only.clear)
        self.addCleanup(dic_dec_only.clear)

        dic_default.extends_type(Customer)
        dic_enc_only.extends_type(Customer, encode=lambda c: json.dumps(c.__dict__))
        dic_dec_only.extends_type(Customer, decode=lambda s: Customer(**json.loads(s)))

        expected = Customer("John", 31, "Main St")
        for target in (dic_default, dic_enc_only, dic_dec_only):
            target["team"] = [expected]
            loaded = target["team"]
            self.assertIsInstance(loaded[0], Customer)
            self.assertEqual(loaded[0].__dict__, expected.__dict__)

    def test_nested_extended_types_across_all_redis_dict_and_python_redis_dict_entrypoints(self):
        """All public mapping, batch, chain, pipeline, and expire_at entrypoints round-trip nested extended types."""
        from redis_dict import PythonRedisDict

        self.dic.extends_type(Person, person_encode, person_decode)
        alice = Person("Alice", 30, "Wonderland")
        bob = Person("Bob", 40, "Builder")

        with self.dic.pipeline():
            self.dic["p_a"] = [alice]
            self.dic["p_b"] = {"lead": (bob,)}

        self.assertEqual(self.dic.get("p_a"), [alice])
        self.assertEqual(self.dic.setdefault("p_c", (alice,)), (alice,))
        self.assertEqual(self.dic.multi_dict("p_"), {"p_a": [alice], "p_b": {"lead": (bob,)}, "p_c": (alice,)})
        self.assertEqual(sorted(self.dic.multi_get("p_"), key=str), sorted([[alice], {"lead": (bob,)}, (alice,)], key=str))

        self.dic.chain_set(["org", "eng"], [alice, bob])
        self.assertEqual(self.dic.chain_get(["org", "eng"]), [alice, bob])
        self.assertEqual(self.dic.multi_chain_get(["org"]), [[alice, bob]])
        self.dic.chain_del(["org", "eng"])
        self.assertNotIn("org:eng", self.dic)

        with self.dic.expire_at(60):
            self.dic["exp_team"] = [alice]
        self.assertEqual(self.dic["exp_team"], [alice])

        copied = self.dic.copy()
        self.assertEqual(copied["p_b"], {"lead": (bob,)})
        self.assertEqual(self.dic.pop("p_c"), (alice,))

        fk_dic = RedisDict(namespace="ext_mat_fromkeys", redis=self.dic.redis)
        self.addCleanup(fk_dic.clear)
        fk_dic.extends_type(Person, person_encode, person_decode)
        fk_dic.fromkeys(["fk_1", "fk_2"], [alice])
        self.assertEqual(fk_dic, {"fk_1": [alice], "fk_2": [alice]})

        py_dic = PythonRedisDict(namespace="ext_mat_py_all", redis=self.dic.redis)
        self.addCleanup(py_dic.clear)
        py_dic.extends_type(Person, person_encode, person_decode)
        py_dic.update({"first": [alice], "second": {"b": (bob,)}})
        self.assertEqual(list(py_dic.values()), [[alice], {"b": (bob,)}])
        self.assertEqual(py_dic.popitem(), ("second", {"b": (bob,)}))
        self.assertEqual(py_dic, {"first": [alice]})

    def test_batch_size_boundaries_199_200_201_keys_with_nested_extended_types(self):
        """Boundary: SCAN/MGET batch boundaries (199, 200, 201 keys) decode all nested extended types."""
        self.dic.extends_type(Person, person_encode, person_decode)
        self.dic.extends_type(HashableTag)

        for count in (199, 200, 201):
            self.dic.clear()
            expected = {
                "item_{:03d}".format(i): [Person("P{}".format(i), i, "St"), (HashableTag("t{}".format(i)),)]
                for i in range(count)
            }
            with self.dic.pipeline():
                for key, val in expected.items():
                    self.dic[key] = val

            self.assertEqual(len(self.dic), count)
            self.assertEqual(self.dic.to_dict(), expected)
            self.assertEqual(len(self.dic.multi_get("item_")), count)

    def test_registered_and_unregistered_subclasses_of_dict_float_tuple_set_and_strenum(self):
        """Subclasses of dict, float, tuple, set, frozenset, OrderedDict, defaultdict, and StrEnum respect extends_type."""
        from collections import OrderedDict, defaultdict
        from enum import IntEnum
        import sys
        from typing import NamedTuple
        from redis_dict.type_management import decode_json, encode_json

        class SmallInt(int):
            pass

        class Priority(IntEnum):
            ONE = 1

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

        unregistered_samples = [
            EncryptedRot13String("secret"),
            SmallInt(7),
            Priority.ONE,
            Score(1.5),
            Point(1, 2),
            PairTuple((1, 2)),
            TaggedList([1]),
            TaggedDict({"a": 1}),
            TaggedSet({1}),
            TaggedFrozenSet({1}),
            TaggedOrderedDict([("a", 1)]),
            TaggedDefaultDict(type(None), {"a": 1}),
        ]
        for sample in unregistered_samples:
            with self.subTest(unregistered=type(sample).__name__):
                with self.assertRaisesRegex(ValueError, type(sample).__name__):
                    self.dic["top_unreg"] = sample
                with self.assertRaisesRegex(TypeError, "is not JSON serializable"):
                    self.dic["nested_unreg"] = [sample]
        for key_sample in (
            EncryptedRot13String("k"),
            SmallInt(7),
            Priority.ONE,
            Score(1.5),
            Point(1, 2),
            PairTuple((1, 2)),
            TaggedFrozenSet({1}),
        ):
            with self.subTest(unregistered_key=type(key_sample).__name__):
                with self.assertRaisesRegex(TypeError, "is not JSON serializable"):
                    self.dic["nested_key_unreg"] = {key_sample: 1}
        self.assertNotIn("top_unreg", self.dic)
        self.assertNotIn("nested_unreg", self.dic)
        self.assertNotIn("nested_key_unreg", self.dic)

        self.dic.extends_type(Score, lambda f: repr(float(f)), lambda s: Score(float(s)))
        self.dic.extends_type(PairTuple, lambda t: encode_json(list(t)), lambda s: PairTuple(decode_json(s)))
        self.dic.extends_type(TaggedDict, lambda d: encode_json(dict(d)), lambda s: TaggedDict(decode_json(s)))
        self.dic.extends_type(TaggedSet, lambda s: encode_json(list(s)), lambda s: TaggedSet(decode_json(s)))
        self.dic.extends_type(
            TaggedFrozenSet, lambda s: encode_json(list(s)), lambda s: TaggedFrozenSet(decode_json(s))
        )
        self.dic.extends_type(
            TaggedOrderedDict, lambda d: encode_json(list(d.items())), lambda s: TaggedOrderedDict(decode_json(s))
        )
        self.dic.extends_type(
            TaggedDefaultDict,
            lambda d: encode_json(dict(d)),
            lambda s: TaggedDefaultDict(type(None), decode_json(s)),
        )

        expected = {
            "items": [
                Score(2.5),
                PairTuple((3, 4)),
                TaggedDict({"k": Score(0.5)}),
                TaggedSet({1, 2}),
                TaggedFrozenSet({3}),
                TaggedOrderedDict([("z", 1), ("a", 2)]),
                TaggedDefaultDict(type(None), {"m": 9}),
            ],
            "keys": {Score(1.5): "score", PairTuple((7, 8)): "pair", TaggedFrozenSet({5}): "fset"},
        }
        self.dic["sub_all"] = expected
        result = self.dic["sub_all"]
        self.assertEqual(result, expected)
        for got, exp in zip(result["items"], expected["items"]):
            self.assertIs(type(got), type(exp))
        self.assertEqual({type(k) for k in result["keys"]}, {Score, PairTuple, TaggedFrozenSet})

        if sys.version_info >= (3, 11):
            from enum import StrEnum

            class Role(StrEnum):
                ADMIN = "admin"

            unreg_dic = RedisDict(namespace="ext_mat_strenum_unreg", redis=self.dic.redis)
            self.addCleanup(unreg_dic.clear)
            with self.assertRaisesRegex(ValueError, "Role"):
                unreg_dic["r_top"] = Role.ADMIN
            with self.assertRaisesRegex(TypeError, "Role is not JSON serializable"):
                unreg_dic["r_nest"] = [Role.ADMIN]

            self.dic.extends_type(Role, lambda r: r.value, Role)
            self.dic["roles"] = {Role.ADMIN: [Role.ADMIN]}
            loaded_roles = self.dic["roles"]
            self.assertIs(type(next(iter(loaded_roles.keys()))), Role)
            self.assertIs(type(loaded_roles[Role.ADMIN][0]), Role)

    def test_overriding_str_via_extends_type_encodes_top_level_and_all_nested_keys_and_values(self):
        """Overriding builtin str via extends_type encodes strings across all 7 containers without plaintext leak."""
        from collections import OrderedDict, defaultdict

        self.dic.extends_type(
            str,
            encode=lambda s: "STR:" + s[::-1],
            decode=lambda raw: raw[4:][::-1],
        )

        self.dic["top_str"] = "topsecret"
        self.assertNotIn("topsecret", self.dic.redis.get(self.dic._format_key("top_str")))
        self.assertEqual(self.dic["top_str"], "topsecret")

        nested = {
            "secretkey": [
                "listsecret",
                ("tuplesecret",),
                {"setsecret"},
                frozenset({"frozensecret"}),
                OrderedDict([("ordkey", "ordsecret")]),
                defaultdict(type(None), {"defkey": "defsecret"}),
            ]
        }
        self.dic["nested_str"] = nested
        raw_nested = self.dic.redis.get(self.dic._format_key("nested_str"))
        for secret_word in (
            "secretkey", "listsecret", "tuplesecret", "setsecret",
            "frozensecret", "ordkey", "ordsecret", "defkey", "defsecret",
        ):
            self.assertNotIn(secret_word, raw_nested)
        self.assertEqual(self.dic["nested_str"], nested)

    def test_overriding_dict_or_list_does_not_contaminate_any_other_builtin_container(self):
        """Overriding dict or list via extends_type leaves tuple, set, frozenset, OrderedDict, and defaultdict intact."""
        from collections import OrderedDict, defaultdict

        self.dic.extends_type(HashableTag)
        tag = HashableTag("ok")
        siblings = {
            "tup": (tag, 1),
            "set": {tag},
            "fset": frozenset({tag}),
            "ord": OrderedDict([("z", tag), ("a", 2)]),
            "def": defaultdict(type(None), {1: tag}),
        }

        dic_override = RedisDict(namespace="ext_mat_dict_ov", redis=self.dic.redis)
        list_override = RedisDict(namespace="ext_mat_list_ov", redis=self.dic.redis)
        self.addCleanup(dic_override.clear)
        self.addCleanup(list_override.clear)
        for target in (dic_override, list_override):
            target.extends_type(HashableTag)
        dic_override.extends_type(dict, lambda d: "D:" + json.dumps(list(d.items())), lambda s: dict(json.loads(s[2:])))
        list_override.extends_type(list, lambda xs: "L:" + json.dumps(xs), lambda s: json.loads(s[2:]))

        for key, expected in siblings.items():
            dic_override[key] = expected
            list_override[key] = expected
            self.assertIs(type(dic_override[key]), type(expected))
            self.assertEqual(dic_override[key], expected)
            self.assertIs(type(list_override[key]), type(expected))
            self.assertEqual(list_override[key], expected)

    def test_overriding_tuple_set_frozenset_ordered_dict_defaultdict_float_and_bool_apply_nested(self):
        """Custom codecs for tuple, set, frozenset, OrderedDict, defaultdict, float, and bool apply at depth >= 2."""
        from collections import OrderedDict, defaultdict

        self.dic.extends_type(tuple, lambda t: "TUP:" + json.dumps(list(t)), lambda s: tuple(json.loads(s[4:])))
        self.dic.extends_type(set, lambda st: "SET:" + json.dumps(sorted(st)), lambda s: set(json.loads(s[4:])))
        self.dic.extends_type(
            frozenset, lambda fs: "FSET:" + json.dumps(sorted(fs)), lambda s: frozenset(json.loads(s[5:]))
        )
        self.dic.extends_type(
            OrderedDict, lambda od: "ORD:" + json.dumps(list(od.items())), lambda s: OrderedDict(json.loads(s[4:]))
        )
        self.dic.extends_type(
            defaultdict,
            lambda dd: "DEF:" + json.dumps(dict(dd)),
            lambda s: defaultdict(type(None), json.loads(s[4:])),
        )
        self.dic.extends_type(float, lambda f: "FLT:" + repr(f), lambda s: float(s[4:]))
        self.dic.extends_type(bool, lambda b: "BOOL:1" if b else "BOOL:0", lambda s: s == "BOOL:1")

        expected = [
            (1, 2),
            {3, 4},
            frozenset({5, 6}),
            OrderedDict([("b", 1), ("a", 2)]),
            defaultdict(type(None), {"k": 9}),
            2.5,
            True,
            False,
        ]
        self.dic["ov_all"] = expected
        raw = self.dic.redis.get(self.dic._format_key("ov_all"))
        for marker in ("TUP:", "SET:", "FSET:", "ORD:", "DEF:", "FLT:", "BOOL:1", "BOOL:0"):
            self.assertIn(marker, raw)

        result = self.dic["ov_all"]
        self.assertEqual(result, expected)
        for got, exp in zip(result, expected):
            self.assertIs(type(got), type(exp))

    def test_deep_tagged_containers_and_ceiling_recursion_error_leave_redis_clean(self):
        """Deep tagged dicts, OrderedDicts, defaultdicts, and tuples round-trip; past-ceiling raises RecursionError."""
        from collections import OrderedDict, defaultdict
        import sys

        self.dic.extends_type(Person, person_encode, person_decode)
        leaf = Person("Bottom", 1, "Floor")
        safe_depth = 800 if sys.version_info >= (3, 12) else 220
        over_depth = 20000 if sys.version_info >= (3, 12) else 400

        deep_ord = leaf
        deep_tup = leaf
        for _ in range(safe_depth):
            deep_ord = OrderedDict([("next", deep_ord)])
            deep_tup = (deep_tup,)

        self.dic["deep_ord"] = deep_ord
        self.dic["deep_tup"] = deep_tup

        cur_ord = self.dic["deep_ord"]
        cur_tup = self.dic["deep_tup"]
        for _ in range(safe_depth):
            self.assertIs(type(cur_ord), OrderedDict)
            cur_ord = cur_ord["next"]
            self.assertIs(type(cur_tup), tuple)
            cur_tup = cur_tup[0]
        self.assertEqual(cur_ord, leaf)
        self.assertEqual(cur_tup, leaf)

        if sys.version_info < (3, 14):
            too_deep = defaultdict(type(None), {"k": leaf})
            for _ in range(over_depth):
                too_deep = defaultdict(type(None), {"k": too_deep})
            with self.assertRaises(RecursionError):
                self.dic["too_deep_dd"] = too_deep
            self.assertNotIn("too_deep_dd", self.dic)

    def test_cycles_across_all_topologies_raise_value_error_and_shared_key_value_dags_succeed(self):
        """Cycles across plain/tagged dict, OrderedDict, defaultdict, and multi-hop fail without writing to Redis."""
        from collections import OrderedDict, defaultdict

        cyc_plain = {}
        cyc_plain["self"] = cyc_plain
        cyc_int = {}
        cyc_int[1] = cyc_int
        cyc_dunder = {"__type__": "x"}
        cyc_dunder["self"] = cyc_dunder
        cyc_ord = OrderedDict()
        cyc_ord["self"] = cyc_ord
        cyc_def = defaultdict(type(None))
        cyc_def["self"] = cyc_def
        hop = {}
        hop["next"] = [(OrderedDict([("back", hop)]),)]

        for idx, bad in enumerate((cyc_plain, cyc_int, cyc_dunder, cyc_ord, cyc_def, hop)):
            with self.subTest(cycle_idx=idx):
                with self.assertRaisesRegex(ValueError, "Circular reference detected"):
                    self.dic["bad_{}".format(idx)] = bad
                self.assertNotIn("bad_{}".format(idx), self.dic)

        self.dic.extends_type(HashableTag)
        shared_tup = (HashableTag("shared"), 1)
        dag = {shared_tup: shared_tup, "pair": [shared_tup, shared_tup]}
        self.dic["dag_kv"] = dag
        self.assertEqual(self.dic["dag_kv"], dag)

    def test_non_weakrefable_slots_codec_and_full_lifecycle_zero_gc_cycles(self):
        """__slots__ = () non-weakrefable encoders work, and full encode/decode/error lifecycle creates zero GC cycles."""
        import gc
        import weakref

        class NonWeakEncoder:
            __slots__ = ()

            def __call__(self, obj):
                return "nw:" + obj.val

        enc = NonWeakEncoder()
        with self.assertRaises(TypeError):
            weakref.ref(enc)
        with self.assertRaises(TypeError):
            weakref.ref(float.hex)

        class Widget:
            def __init__(self, val):
                self.val = val

            def __eq__(self, other):
                return isinstance(other, Widget) and self.val == other.val

        class HexFloat(float):
            pass

        self.dic.extends_type(Widget, enc, lambda s: Widget(s[3:]))
        self.dic.extends_type(HexFloat, float.hex, HexFloat.fromhex)
        self.dic["w_top"] = Widget("one")
        self.dic["w_nest"] = {"items": [Widget("two"), (Widget("three"), HexFloat(1.5))]}
        self.assertEqual(self.dic["w_top"], Widget("one"))
        self.assertEqual(self.dic["w_nest"], {"items": [Widget("two"), (Widget("three"), HexFloat(1.5))]})
        self.assertIs(type(self.dic["w_nest"]["items"][1][1]), HexFloat)

        shared_redis = self.dic.redis
        gc_was_enabled = gc.isenabled()
        gc.collect()
        gc.disable()
        cls_ref = None
        try:
            def run_scoped_lifecycle():
                class Ephemeral:
                    def __init__(self, v):
                        self.v = v

                    def __eq__(self, other):
                        return isinstance(other, Ephemeral) and self.v == other.v

                def eph_enc(e):
                    return e.v

                temp = RedisDict(namespace="ext_mat_gc_full", redis=shared_redis)
                temp.extends_type(Ephemeral, eph_enc, Ephemeral)
                item = Ephemeral("a")
                temp["ok"] = {"list": [item, (Ephemeral("b"),)]}
                assert temp["ok"] == {"list": [Ephemeral("a"), (Ephemeral("b"),)]}
                try:
                    temp["fail"] = [object()]
                except TypeError:
                    pass
                wrapped_enc = temp.encoding_registry["Ephemeral"]
                temp.clear()
                return weakref.ref(temp), weakref.ref(wrapped_enc), weakref.ref(item), weakref.ref(Ephemeral)

            dic_ref, wrapped_ref, item_ref, cls_ref = run_scoped_lifecycle()
            self.assertIsNone(dic_ref())
            self.assertIsNone(wrapped_ref())
            self.assertIsNone(item_ref())
        finally:
            if gc_was_enabled:
                gc.enable()
        gc.collect()
        self.assertIsNone(cls_ref())

    def test_spoofing_all_twenty_builtin_names_and_key_delimiter_variants_are_rejected(self):
        """All 20 built-in type names reject unregistered lookalikes, and key_delimiter checks start/middle/end/custom."""
        builtin_names = [
            "str", "int", "float", "bool", "NoneType",
            "list", "dict", "tuple", "set", "frozenset", "OrderedDict", "defaultdict",
            "datetime", "date", "time", "timedelta", "Decimal", "complex", "bytes", "UUID",
        ]
        for name in builtin_names:
            with self.subTest(builtin_name=name):
                Fake = type(name, (), {"__str__": lambda self: "1"})
                with self.assertRaisesRegex(ValueError, name):
                    self.dic["spoof_top"] = Fake()
                with self.assertRaisesRegex(TypeError, "is not JSON serializable"):
                    self.dic["spoof_val"] = [Fake()]
                with self.assertRaisesRegex(TypeError, "is not JSON serializable"):
                    self.dic["spoof_key"] = {Fake(): 1}

        def make_key_cls():
            class KeyTok:
                def __init__(self, x):
                    self.x = x
            return KeyTok

        KeyTokA = make_key_cls()
        KeyTokB = make_key_cls()
        self.dic.extends_type(KeyTokA, lambda k: k.x, KeyTokA)
        with self.assertRaisesRegex(TypeError, "KeyTok is not JSON serializable"):
            self.dic["bad_key_tok"] = {KeyTokB("spoof"): 1}

        for bad_name in (":Leading", "Mid:dle", "Trailing:", ":"):
            with self.subTest(bad_name=bad_name):
                Bad = type(bad_name, (), {"encode": lambda self: "x", "decode": classmethod(lambda cls, s: cls())})
                with self.assertRaisesRegex(ValueError, "key_delimiter"):
                    self.dic.extends_type(Bad)

        pipe_dic = RedisDict(namespace="ext_mat_pipe_delim", redis=self.dic.redis)
        pipe_dic.key_delimiter = "|"
        self.addCleanup(pipe_dic.clear)
        BadPipe = type("Bad|Pipe", (), {"encode": lambda self: "x", "decode": classmethod(lambda cls, s: cls())})
        with self.assertRaisesRegex(ValueError, "key_delimiter"):
            pipe_dic.extends_type(BadPipe)

        pipe_dic.extends_type(Person, person_encode, person_decode)
        alice = Person("Alice", 30, "Wonderland")
        pipe_dic["team"] = [alice]
        self.assertEqual(pipe_dic["team"], [alice])

    def test_max_string_size_boundary_applies_to_str_subclasses_via_isinstance(self):
        """Boundary: _valid_input enforces _max_string_size (limit - 1 vs limit) on str-subclass values and keys."""
        bounded = RedisDict(namespace="ext_mat_max_str", redis=self.dic.redis)
        bounded._max_string_size = 16
        self.addCleanup(bounded.clear)
        bounded.extends_type(EncryptedRot13String, rot13_encode, rot13_decode)

        ok_val = EncryptedRot13String("v" * 15)
        bounded["ok"] = ok_val
        self.assertEqual(bounded["ok"], ok_val)

        with self.assertRaisesRegex(ValueError, "maximum limit"):
            bounded["bad"] = EncryptedRot13String("v" * 16)
        with self.assertRaisesRegex(ValueError, "maximum limit"):
            bounded[EncryptedRot13String("k" * 16)] = "ok"


if __name__ == '__main__':
    unittest.main()
