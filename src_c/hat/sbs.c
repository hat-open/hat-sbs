#include "sbs.h"
#include <string.h>


size_t hat_sbs_encode_boolean(hat_buff_t *buff, bool value) {
    if (!hat_buff_available(buff))
        return 1;

    buff->data[buff->pos] = value ? 0x01 : 0x00;
    buff->pos += 1;
    return HAT_SBS_SUCCESS;
}


size_t hat_sbs_encode_integer(hat_buff_t *buff, int64_t value) {
    size_t size = 1;
    for (int64_t temp = value >> 6; temp != 0 && temp != -1; temp >>= 7)
        size += 1;

    if (hat_buff_available(buff) < size)
        return size;

    uint8_t *data = buff->data + buff->pos;

    for (size_t i = size; i > 0; --i) {
        data[i - 1] = value & 0x7F;
        value >>= 7;
    }

    data[size - 1] |= 0x80;

    buff->pos += size;
    return HAT_SBS_SUCCESS;
}


size_t hat_sbs_encode_float(hat_buff_t *buff, double value) {
    if (hat_buff_available(buff) < 8)
        return 8;

    uint8_t *data = buff->data + buff->pos;

    uint64_t temp;
    memcpy(&temp, &value, 8);

    for (size_t i = 8; i > 0; --i) {
        data[i - 1] = temp & 0xFF;
        temp >>= 8;
    }

    buff->pos += 8;
    return HAT_SBS_SUCCESS;
}


size_t hat_sbs_encode_string(hat_buff_t *buff, uint8_t *value,
                             size_t value_len) {
    size_t size = hat_sbs_encode_integer(NULL, value_len) + value_len;
    if (hat_buff_available(buff) < size)
        return size;

    hat_sbs_encode_integer(buff, value_len);
    return hat_buff_write(buff, value, value_len);
}


size_t hat_sbs_encode_bytes(hat_buff_t *buff, uint8_t *value,
                            size_t value_len) {
    return hat_sbs_encode_string(buff, value, value_len);
}


size_t hat_sbs_encode_array_header(hat_buff_t *buff, size_t len) {
    return hat_sbs_encode_integer(buff, len);
}


size_t hat_sbs_encode_choice_header(hat_buff_t *buff, size_t id) {
    return hat_sbs_encode_integer(buff, id);
}


int hat_sbs_decode_boolean(hat_buff_t *buff, bool *value) {
    if (!hat_buff_available(buff))
        return HAT_SBS_ERROR;

    *value = buff->data[buff->pos];
    buff->pos += 1;
    return HAT_SBS_SUCCESS;
}


int hat_sbs_decode_integer(hat_buff_t *buff, int64_t *value) {
    size_t available = hat_buff_available(buff);
    uint8_t *data = buff->data + buff->pos;

    size_t size = 0;
    while (size < available && !(data[size] & 0x80))
        size += 1;
    if (size >= available)
        return HAT_SBS_ERROR;
    size += 1;

    int64_t temp = ((data[0] & 0x40) ? -1 : 0);
    for (size_t i = 0; i < size; ++i) {
        if (temp < -((int64_t)1 << 56) || temp >= ((int64_t)1 << 56))
            return HAT_SBS_ERROR;

        temp = (int64_t)(((uint64_t)temp << 7) | (data[i] & 0x7F));
    }

    *value = temp;
    buff->pos += size;
    return HAT_SBS_SUCCESS;
}


int hat_sbs_decode_float(hat_buff_t *buff, double *value) {
    if (hat_buff_available(buff) < 8)
        return HAT_SBS_ERROR;

    uint8_t *data = buff->data + buff->pos;

    uint64_t temp = 0;
    for (size_t i = 0; i < 8; ++i)
        temp = (temp << 8) | data[i];

    memcpy(value, &temp, 8);

    buff->pos += 8;
    return HAT_SBS_SUCCESS;
}


int hat_sbs_decode_string(hat_buff_t *buff, uint8_t **value,
                          size_t *value_len) {
    size_t pos = buff->pos;

    int64_t size;
    if (hat_sbs_decode_integer(buff, &size))
        return HAT_SBS_ERROR;

    if (size < 0 || hat_buff_available(buff) < size) {
        buff->pos = pos;
        return HAT_SBS_ERROR;
    }

    *value = hat_buff_read(buff, size);
    *value_len = size;
    return HAT_SBS_SUCCESS;
}


int hat_sbs_decode_bytes(hat_buff_t *buff, uint8_t **value, size_t *value_len) {
    return hat_sbs_decode_string(buff, value, value_len);
}


int hat_sbs_decode_array_header(hat_buff_t *buff, size_t *len) {
    int64_t temp_len;
    if (hat_sbs_decode_integer(buff, &temp_len))
        return HAT_SBS_ERROR;

    if (temp_len < 0)
        return HAT_SBS_ERROR;

    *len = temp_len;
    return HAT_SBS_SUCCESS;
}


int hat_sbs_decode_choice_header(hat_buff_t *buff, size_t *id) {
    int64_t temp_id;
    if (hat_sbs_decode_integer(buff, &temp_id))
        return HAT_SBS_ERROR;

    if (temp_id < 0)
        return HAT_SBS_ERROR;

    *id = temp_id;
    return HAT_SBS_SUCCESS;
}
