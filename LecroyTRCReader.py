import struct
from collections import namedtuple
import numpy as np


WaveDesc = namedtuple(
    'WaveDesc', [
        'descriptor_name',  # str
        'template_name',  # str
        'comm_type',  # int
        'comm_order',  # int
        'wave_desc_length',  # int
        'user_text_length',  # int
        'reserved_1',  # int
        'trig_time_length',  # int
        'ris_time_length',  # int
        'reserved_2',  # int
        'wave_1_length',  # int
        'wave_2_length',  # int
        'reserved_3',  # int
        'reserved_4',  # int
        'instrument_name',  # str
        'instrument_number',  # int
        'trace_label',  # str
        'reserved_5',  # int
        'wave_count',  # int
        'points_per_screen',  # int
        'first_valid',  # int
        'last_valid',  # int
        'first_point',  # int
        'sparsing_factor',  # int
        'segment_no',  # int
        'subarray_count',  # int
        'sweeps_per_acq',  # int
        'points_per_pair',  # int
        'pair_offset',  # int
        'vertical_gain',  # float
        'vertical_offset',  # float
        'max_value',  # float
        'min_value',  # float
        'nominal_bits',  # int
        'nominal_subarray_count',  # int
        'horizontal_interval',  # float
        'horizontal_offset',  # float
        'pixel_offset',  # float
        'vertical_unit',  # str
        'horizontal_unit',  # str
        'horizontal_uncertainty',  # float
        'trigger_time_second',  # float
        'trigger_time_minute',  # int
        'trigger_time_hour',  # int
        'trigger_time_day',  # int
        'trigger_time_month',  # int
        'trigger_time_year',  # int
        'reserved_6',  # int
        'acquisition_duration',  # float
        'ca_record_type',  # int
        'processing_type',  # int
        'reserved_7',  # int
        'ris_sweeps',  # int
        'time_base',  # int
        'vertical_coupling',  # int
        'probe_attenuation',  # float
        'fixed_vertical_gain',  # int
        'band_width_limit',  # int
        'vertical_vernier',  # float
        'acq_vertical_offset',  # float
        'wave_source',  # int
        'user_text',  # str
        'trig_time',  # np.ndarray | None
        'trig_offset',  # np.ndarray | None
        'ris_time',  # np.ndarray | None
        'wave_1',  # np.ndarray | None
        'wave_2'  # np.ndarray | None
    ]
)


WAVE_DESC_STRUCT = "<16s16sHHIIIIIIIIII16sI16sIIIIIIIIIIHHffffHHfdd48s48sfdBBBBHHfHHHHHHfHHffH"


def trc_reader(raw_data):
    # Find offset
    off = raw_data.index(b'WAVEDESC')  # raw_data.index('#9') + 11
    # Decode struct
    fields = struct.unpack_from(WAVE_DESC_STRUCT, raw_data, offset=off)
    fields += (None,) * 6
    wd = WaveDesc(*fields)
    if not wd.descriptor_name.startswith(b'WAVEDESC\x00'):
        raise RuntimeError("Invalid data from the oscilloscope")
    if wd.comm_order == 0:
        raise RuntimeError("Oscilloscope uses big-endian. Use COMM_ORDER LO.")
    # Decode following data (assuming LE transmission and LE CPU)
    off += struct.calcsize(WAVE_DESC_STRUCT)
    d = {}
    # --> user text
    l = wd.user_text_length
    if l > 0:
        d["user_text"] = struct.unpack_from("<%ds" % l, raw_data, off)[0]
        off += l
    # Note that np.frombuffer does NOT copy the data, saving us time
    # --> trig time (seq.)
    l = wd.trig_time_length
    if l > 0:
        tt = np.frombuffer(raw_data, np.double, l // 8, off)
        d["trig_time"] = tt[::2]
        d["trig_offset"] = tt[1::2]
        off += l
    # --> RIS time
    l = wd.ris_time_length
    if l > 0:
        d["ris_time"] = np.frombuffer(raw_data, np.double, l // 8, off)
        off += l
    # --> Data (already converted, assuming word transmission)
    l = wd.wave_1_length
    if l > 0:
        raw = np.frombuffer(raw_data, np.int16, l // 2, off)
        d["wave_1"] = wd.vertical_gain * raw - wd.vertical_offset
        off += l
    l = wd.wave_2_length
    if l > 0:
        raw = np.frombuffer(raw_data, np.int16, l // 2, off)
        d["wave_2"] = wd.vertical_gain * raw - wd.vertical_offset
        off += l
    return wd._replace(**d)
