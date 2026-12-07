import struct

from hat import util

from hat.sbs.serializer import common


class PySerializer(common.Serializer):
    """Serializer implementation in Python"""

    @staticmethod
    def encode(refs: dict[common.Ref, common.Type],
               t: common.Type,
               value: common.Data
               ) -> util.Bytes:
        data = bytearray()
        _encode_generic(data, refs, t, value)
        return data

    @staticmethod
    def decode(refs: dict[common.Ref, common.Type],
               t: common.Type,
               data: util.Bytes
               ) -> common.Data:
        value, _ = _decode_generic(refs, t, memoryview(data))
        return value


def _encode_generic(data, refs, t, value):
    while type(t) is common.Ref:
        t = refs[t]

    _encoders[type(t)](data, refs, t, value)


def _decode_generic(refs, t, data):
    while type(t) is common.Ref:
        t = refs[t]

    return _decoders[type(t)](refs, t, data)


def _encode_None(data, refs, t, value):
    pass


def _decode_None(refs, t, data):
    return None, data


def _encode_Boolean(data, refs, t, value):
    data.append(1 if value else 0)


def _decode_Boolean(refs, t, data):
    return bool(data[0]), data[1:]


def _encode_Integer(data, refs, t, value):
    _write_integer(data, value)


def _decode_Integer(refs, t, data):
    return _read_integer(data)


def _encode_Float(data, refs, t, value):
    data.extend(struct.pack('>d', value))


def _decode_Float(refs, t, data):
    return struct.unpack('>d', data[:8])[0], data[8:]


def _encode_String(data, refs, t, value):
    ret = value.encode('utf-8')

    _write_integer(data, len(ret))
    data.extend(ret)


def _decode_String(refs, t, data):
    string_len, data = _read_integer(data)
    if string_len < 0 or string_len > len(data):
        raise ValueError('invalid string length')

    return str(data[:string_len], encoding='utf-8'), data[string_len:]


def _encode_Bytes(data, refs, t, value):
    _write_integer(data, len(value))
    data.extend(value)


def _decode_Bytes(refs, t, data):
    bytes_len, data = _read_integer(data)
    if bytes_len < 0 or bytes_len > len(data):
        raise ValueError('invalid bytes length')

    return bytes(data[:bytes_len]), data[bytes_len:]


def _encode_Array(data, refs, t, value):
    _write_integer(data, len(value))

    for i in value:
        _encode_generic(data, refs, t.t, i)


def _decode_Array(refs, t, data):
    count, data = _read_integer(data)
    if count < 0:
        raise ValueError('invalid array header')

    ret = []
    for _ in range(count):
        i, data = _decode_generic(refs, t.t, data)
        ret.append(i)

    return ret, data


def _encode_Record(data, refs, t, value):
    if not t.entries:
        raise ValueError('empty entries')

    for entry_name, entry_type in t.entries:
        _encode_generic(data, refs, entry_type, value[entry_name])


def _decode_Record(refs, t, data):
    if not t.entries:
        raise ValueError('empty entries')

    ret = {}
    for entry_name, entry_type in t.entries:
        ret[entry_name], data = _decode_generic(refs, entry_type, data)

    return ret, data


def _encode_Choice(data, refs, t, value):
    if not t.entries:
        raise ValueError('empty entries')

    for i, (entry_name, entry_type) in enumerate(t.entries):
        if entry_name == value[0]:
            break
    else:
        raise Exception('invalid entry name')

    _write_integer(data, i)
    _encode_generic(data, refs, entry_type, value[1])


def _decode_Choice(refs, t, data):
    if not t.entries:
        raise ValueError('empty entries')

    i, data = _read_integer(data)
    if i < 0:
        raise ValueError('invalid choice index')

    entry_name, entry_type = t.entries[i]
    value, data = _decode_generic(refs, entry_type, data)
    return (entry_name, value), data


def _write_integer(data, value):
    if -0x40 <= value < 0x40:
        data.append((value & 0x7F) | 0x80)
        return

    size = ((value if value >= 0 else ~value).bit_length() + 7) // 7

    for shift in range(7 * (size - 1), 0, -7):
        data.append((value >> shift) & 0x7F)

    data.append((value & 0x7F) | 0x80)


def _read_integer(data):
    ret = -1 if data[0] & 0x40 else 0

    while True:
        ret = (ret << 7) | (data[0] & 0x7F)
        if data[0] & 0x80:
            return ret, data[1:]

        data = data[1:]


_encoders = {common.NoneType: _encode_None,
             common.BooleanType: _encode_Boolean,
             common.IntegerType: _encode_Integer,
             common.FloatType: _encode_Float,
             common.StringType: _encode_String,
             common.BytesType: _encode_Bytes,
             common.ArrayType: _encode_Array,
             common.RecordType: _encode_Record,
             common.ChoiceType: _encode_Choice}

_decoders = {common.NoneType: _decode_None,
             common.BooleanType: _decode_Boolean,
             common.IntegerType: _decode_Integer,
             common.FloatType: _decode_Float,
             common.StringType: _decode_String,
             common.BytesType: _decode_Bytes,
             common.ArrayType: _decode_Array,
             common.RecordType: _decode_Record,
             common.ChoiceType: _decode_Choice}
