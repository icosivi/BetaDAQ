#!/usr/bin/env python3
"""Simple CAEN PS control script.
Reads the voltages and currents ~ every second.
If the --ch#, --ch#-i, or --switch#i arguments are given, first ASKS FOR
CONFIRMATION, then changes the voltages/currents, and finally reads
voltages and currents ~ every second.
"""
import argparse
import datetime
from itertools import count
from math import inf
import re
import sys
import time
import pyvisa

N_CH = 4
_RE_RESP_ERR = re.compile(r"#BD:\d+,\w+:ERR")
_RE_RESP_OK = re.compile(r"#BD:\d+,CMD:OK(?:,VAL:(.+))?")


class SimpleCaenPowerSupply:
    """Simple CAEN DT147xET power supply control class"""

    def __init__(self, resource_name="ASRL/dev/ttyACM0::INSTR", lbusaddr=6):
        self._lbusaddr = int(lbusaddr)
        # Open instrument
        rm = pyvisa.ResourceManager("@py")
        self._inst = rm.open_resource(resource_name)
        # Check model
        idn = self._inst.query(f"$BD:{self._lbusaddr:02d},CMD:MON,PAR:BDNAME")
        if not any(x in idn for x in ("DT1471ET", "DT1470ET")):
            raise RuntimeError(f"Not a supported CAEN PS model: {idn:r}")
        # Configure communication
        self._inst.read_termination = "\r\n"
        self._inst.write_termination = "\r\n"
        # Check that the remote status is set on the PS
        remote_status = self.check_remote_status()
        if "LOCAL" in remote_status:
            raise RuntimeError(
                "The control status is set to LOCAL on the PS."
                " Please manually set it to REMOTE."
            )

    def _query(self, par, channel=None, delay=0.0):
        if delay > 0:
            time.sleep(delay)
        ch = "" if channel is None else f",CH:{channel:d}"
        command = f"$BD:{self._lbusaddr:02d},CMD:MON{ch},PAR:{par}"
        output = self._inst.query(command).strip()
        if not output:
            return None
        if m := _RE_RESP_OK.fullmatch(output):
            if m[1] and ";" in m[1]:
                return m[1].split(";")
            return m[1]  # Will be None if output does not have the ,VAL:** ending
        if m := _RE_RESP_ERR.fullmatch(output):
            raise RuntimeError(f"CAEN PS command error {output!r} from query {command!r}")
        else:
            raise RuntimeError(f"CAEN PS unexpected response {output!r} to query {command!r}")
        return None  # Unnecessary, but adds clarity

    def _set(self, par, value=None, channel=None):
        ch = "" if channel is None else f",CH:{channel:d}"
        vl = "" if value is None else f",VAL:{value}"
        command = f"$BD:{self._lbusaddr:02d},CMD:SET{ch},PAR:{par}{vl}"
        output = self._inst.query(command).strip()
        if not _RE_RESP_OK.match(output):
            raise RuntimeError(f"CAEN PS unexpected response {output!r} to query {command!r}")

    def check_remote_status(self):
        return self._query("BDCTR")

    def channel_switch(self, channel, on):
        cmd = "ON" if on else "OFF"
        print(f"Switching {cmd} channel {channel}")
        if on:
            self._set(cmd, channel=channel)
        else:
            # Set voltage to zero rather than turn off (goes into kill
            # and needs manual intervention to resume)
            self.set_voltage(channel, 0, False)

    def set_voltage(self, channel, value, wait=True, cutoff=1.5, timeout=inf):
        print(f"Setting channel {channel} to {value:.2f}V")
        self._set("VSET", value, channel)
        if wait:
            self.wait_voltage(channel, value, cutoff, timeout)

    def set_current(self, channel, value):
        print(f"Setting channel {channel} to {value:.2f}uA")
        self._set("ISET", value, channel)

    def read_voltage(self, channel):
        return float(self._query("VMON", channel))

    def read_current(self, channel):
        return float(self._query("IMON", channel))

    def read_voltage_setpoint(self, channel):
        return float(self._query("VSET", channel))

    def read_current_setpoint(self, channel):
        return float(self._query("ISET", channel))

    def wait_voltage(self, channel, target_voltage=None, cutoff=1.5, timeout=inf):
        if target_voltage is None:
            target_voltage = float(self._query("VSET", channel))
        print(f"Waiting for ch {channel} to ramp to {target_voltage:.2f}V")
        for i in count():
            v = float(self._query("VMON", channel, delay=0.5))
            if abs(v - target_voltage) < cutoff:
                break
            if i > timeout / 0.5:
                print(f"Channel {channel} ramp timed out ({timeout:.4g}s)")
                break
            print(f"Voltage on ch {channel} = {v:.2f}", end='\r')
        print(f"Finished ramping channel {channel}, now at {v:.2f}V")
        return abs(v - target_voltage) < cutoff

    def close(self):
        # Do NOT power off anything for this script
        self._inst.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()


parser = argparse.ArgumentParser(description=__doc__)
gr = parser.add_argument_group("CONNECTION")
gr.add_argument("--resource", default="ASRL/dev/ttyACM0::INSTR",
                help="VISA resource name, default %(default)r")
gr.add_argument("--lbusaddr", type=int, default=6,
                help="LBusAddr for the remote connection, default %(default)d")
for i in range(N_CH):
    gr = parser.add_argument_group(f"CHANNEL {i}")
    gr.add_argument(f"--ch{i}", type=float, default=None, metavar="V",
                    help=f"Sets channel {i} voltage if given (in V)")
    gr.add_argument(f"--ch{i}-i", type=float, default=None, metavar="I",
                    help=f"Sets channel {i} current if given (in uA)")
    gr.add_argument(f"--switch{i}", choices=['on', 'off'], default=None,
                    help=f"Turns channel {i} on or off if given")
args = parser.parse_args()

print(args)

with SimpleCaenPowerSupply(args.resource, args.lbusaddr) as ps:
    # Check if we have to set any voltage/current
    switches, voltages, currents = {}, {}, {}  # {ch_index: value_to_set}
    for ch in range(N_CH):
        s = getattr(args, f"switch{ch}")
        if s is not None:
            print(f" - WIll switch {s.upper()} channel {ch}")
            switches[ch] = s == 'on'
        v = getattr(args, f"ch{ch}")
        if v is not None:
            print(f" - Will set CH{ch} voltage to {v:.2f}V")
            voltages[ch] = v
        i = getattr(args, f"ch{ch}_i")
        if i is not None:
            print(f" - Will set CH{ch} current to {i:.2f}uA")
            currents[ch] = i
    if switches or voltages or currents:  # If we noted any value to set
        # Ask for confirmation
        if input("Are you sure [yes/no]? ") != 'yes':
            print("Exiting WITHOUT changing anything")
            sys.exit(1)
        for ch, s in voltages.items():
            ps.channel_switch(ch, s)
        for ch, v in voltages.items():
            ps.set_voltage(ch, v, wait=False)
        for ch, i in currents.items():
            ps.set_current(ch, i)

    # Read and report values every second
    try:
        while True:
            now = datetime.datetime.now()
            now_str = f"{now.hour:02d}:{now.minute:02d}:{now.second:02d}"
            print(now_str, " ".join(f"  CH{i} " for i in range(N_CH)))
            print("VMON[V] ", " ".join(f"{ps.read_voltage(i):6.1f}" for i in range(N_CH)))
            print("IMON[uA] ", " ".join(f"{ps.read_current(i):6.5g}" for i in range(N_CH)))
            print("VSET[V] ", " ".join(f"{ps.read_voltage_setpoint(i):6.1f}" for i in range(N_CH)))
            print("ISET[uA] ", " ".join(f"{ps.read_current_setpoint(i):6.5g}" for i in range(N_CH)))
            print("Press CTRL+C to stop")
            time.sleep(1)
    except KeyboardInterrupt:
        pass
