`hat.sbs` - Python simple binary serialization library
======================================================

This library provides Python implementation of :ref:`SBS <sbs>` parser and
data serializer.


Python data types
-----------------

Translation between SBS types and Python types is done according to following
translation table:

    +----------+------------------+
    | SBS type | Python type      |
    +==========+==================+
    | None     | NoneType         |
    +----------+------------------+
    | Boolean  | bool             |
    +----------+------------------+
    | Integer  | int              |
    +----------+------------------+
    | Float    | float            |
    +----------+------------------+
    | String   | str              |
    +----------+------------------+
    | Bytes    | bytes            |
    +----------+------------------+
    | Array    | list[Data]       |
    +----------+------------------+
    | Record   | dict[str, Data]  |
    +----------+------------------+
    | Choice   | tuple[str, Data] |
    +----------+------------------+

Derived type ``Optional(a)`` is ``Choice`` type, so its values are represented
as ``('none', None)`` or ``('value', <value>)``.

`hat.sbs` provides data type definition as::

    Data: typing.TypeAlias = (None | bool | int | float | str | bytes |
                              typing.List['Data'] |
                              typing.Dict[str, 'Data'] |
                              typing.Tuple[str, 'Data'])


Repository
----------

`hat.sbs.Repository` is used as collection of interconnected SBS schemas.
Repository is created from any number of arguments, where each argument can be:

* `str` containing SBS schema
* `pathlib.Path` referencing `.sbs` file
* `pathlib.Path` referencing directory which is recursively searched for `.sbs`
  files
* other `Repository` instance

String arguments are always parsed as SBS schemas (they are not treated as
file paths). Module names must be unique across all arguments - creation of
repository fails if same module name is defined more than once.

Instance of `Repository` can be represented as JSON data enabling efficient
storage and reconstruction of SBS repositories (e.g. repository can be
exported with `to_json` and later recreated with `from_json` without parsing
`.sbs` files). If `from_json` is called with `pathlib.Path`, JSON data is
read from that file - any other argument is considered to be already decoded
JSON data.

Once `Repository` instance is initialized, methods `encode` and `decode`
are used for SBS data serialization. Type used for encoding/decoding is
identified by its name:

* user-defined types are referenced as ``'<module_name>.<type_name>'``
  (e.g. ``'Module.T'``)
* builtin simple types are referenced only by type name (e.g. ``'Integer'``)
* instead of string, `hat.sbs.Ref` can be used (e.g.
  ``hat.sbs.Ref('Module', 'T')``)

`hat.sbs` provides two serializer implementations:

* `hat.sbs.CSerializer`

  SBS serializer implemented as C extension.

* `hat.sbs.PySerializer`

  Pure Python implementation of SBS serializer.

Serializer used by `encode` and `decode` can be selected with `serializer`
argument. By default, `hat.sbs.DefaultSerializer` is used, which is
`CSerializer` if C extension is available and `PySerializer` otherwise.

`CSerializer` supports only ``Integer`` values that can be represented as
64-bit signed integers, while `PySerializer` supports integers of arbitrary
size.

::

    class Repository:

        def __init__(self,
                     *args: typing.Union['Repository', pathlib.Path, str]): ...

        def encode(self,
                   name: str | Ref,
                   value: Data, *,
                   serializer: type[Serializer] = DefaultSerializer
                   ) -> util.Bytes: ...

        def decode(self,
                   name: str | Ref,
                   data: util.Bytes, *,
                   serializer: type[Serializer] = DefaultSerializer
                   ) -> Data: ...

        def to_json(self) -> json.Data: ...

        @staticmethod
        def from_json(data: pathlib.Path | json.Data) -> 'Repository': ...

Example usage::

    import hat.sbs

    repo = hat.sbs.Repository('''
        module Module

        Entry(K, V) = Record {
            key: K
            value: V
        }

        T = Array(Optional(Entry(String, Integer)))
    ''')
    data = [
        ('none', None),
        ('value', {
            'key': 'abc',
            'value': 123
        })
    ]
    encoded_data = repo.encode('Module.T', data)
    decoded_data = repo.decode('Module.T', encoded_data)
    assert data == decoded_data


API
---

API reference is available as part of generated documentation:

    * `Python hat.sbs module <py_api/hat/sbs.html>`_
