'''
Scope and Power supply producer
'''

#from DAQConfigReader import *
from Lecroy import *
from CAEN_PS import *
import datetime
import os
import threading
import time

class ScopeProducer:
    def __init__(self, configFile ):
        #self._config = DAQConfig()
        #self._config.ReadDAQConfig( configFileName )
        self._config = configFile
        self.Scope = ""

        if "lecroy" in self._config.ScopeName:
            print("Lecroy scope is produced.")
            self.Scope = LecroyScope( self._config.ScopeIP )
            print("Setting up scope trigger and power supply.")
            self.Scope.Arm_trigger( self._config.TriggerSetting[0], self._config.TriggerSetting[1], self._config.TriggerSetting[2], self._config.TriggerSetting[3] )
            print("Enabling scope channels...")
            for ch in self._config.EnableChannelList:
                self.Scope.Set_Channel_Display(ch, "ON")

            print("Producing scope methods...")

            def Produce_GetWaveform():
                def GetWaveform( ChannelList):
                    return self.Scope.Get_Waveform(ChannelList)
                return GetWaveform
            self.GetWaveform = Produce_GetWaveform()

            def Produce_WaitTrigger():
                def WaitTrigger(timeout=1000.0, trigger_scan=None):
                    status = self.Scope.Wait_For_Next_Trigger(timeout,trigger_scan)
                    return status
                return WaitTrigger
            self.WaitForTrigger = Produce_WaitTrigger()

            def Produce_SetTrigger():
                def SetTrigger(Channel, Threshold, Polarity, Mode):
                    self.Scope.Arm_trigger(Channel, Polarity, Threshold, Mode)
                return SetTrigger
            self.SetTrigger = Produce_SetTrigger()


class PowerSupplyProducer:
    def __init__(self, configFile ):
        #configParser = DAQConfig()
        #self._config = configParser.ReadDAQConfig( configFileName )
        self._config = configFile
        self.PowerSupply = ""

        self.ConfirmVoltage = ""
        self.SetVoltage = ""
        self.CurrentReader = ""
        self.Close = ""

        self._monitor_thread = None
        self._monitor_lock = threading.Lock()
        self._monitor_latest = {}  # {ch: (VMON[V], IMON[uA])}

        if True:
            print("Caen power supply is produced")
            self.PowerSupply = SimpleCaenPowerSupply()
            self.PowerSupply.Set_Compliance( self._config.PSSoftwareComplicance/2.0, self._config.PSSoftwareComplicance/5.0)
            for ch in self._config.PSChannelList:
                self.PowerSupply.channel_switch(ch, "ON")
                voltage_now = self.PowerSupply.voltage_monitor_value(ch,0)  #0
                self.PowerSupply.set_voltage(ch, voltage_now)
            #self.PowerSupply.set_voltage( self._config.PSTriggerChannel, self._config.TriggerVoltage )

            def Produce_ConfirmVoltage():
                def ConfirmVoltage( PS_Channel, TargetVoltage ):
                    return self.PowerSupply.confirm_voltage(PS_Channel, TargetVoltage )
                return ConfirmVoltage
            self.ConfirmVoltage = Produce_ConfirmVoltage()

            def Produce_SetVoltage():
                def SetVoltage( PS_Channel, TargetVoltage ):
                    self.PowerSupply.set_voltage( PS_Channel, TargetVoltage )
                return SetVoltage
            self.SetVoltage = Produce_SetVoltage()

            def Produce_CurrentReader():
                def CurrentReader( PS_Channel ):
                    return self.PowerSupply.current_monitor_value( PS_Channel, 0)
                return CurrentReader
            self.CurrentReader = Produce_CurrentReader()

            def Produce_VoltageReader():
                def VoltageReader( PS_Channel ):
                    return self.PowerSupply.voltage_monitor_value( PS_Channel, 0)
                return VoltageReader
            self.VoltageReader = Produce_VoltageReader()

            def Produce_Close():
                def Close():
                    self.StopCurrentMonitor()
                    return self.PowerSupply.close("ALL")
                return Close
            self.Close = Produce_Close()

    #===========================================================================
    # Current monitor: background thread reading VMON/IMON of channel_list every
    # `interval` seconds and appending them to fileName (comma separated).
    # While it runs it is the ONLY user of the CAEN serial line: do not call
    # the other PowerSupply methods until StopCurrentMonitor() returns.

    def StartCurrentMonitor(self, channel_list, fileName, interval=300.0):
        self._monitor_channels = list(channel_list)
        self._monitor_stop = threading.Event()
        write_header = not os.path.exists(fileName) or os.path.getsize(fileName) == 0
        self._monitor_file = open(fileName, "a")
        if write_header:
            header = ["date", "unix_time"]
            for ch in self._monitor_channels:
                header += ["V{}[V]".format(ch), "I{}[uA]".format(ch)]
            self._monitor_file.write(",".join(header) + "\n")
        # first reading done here, so MonitorLatest() is filled on return
        self._MonitorReadAndWrite()
        self._monitor_thread = threading.Thread(target=self._MonitorLoop, args=(float(interval),))
        self._monitor_thread.daemon = True  # no daemon= kwarg in Python 2
        self._monitor_thread.start()

    def StopCurrentMonitor(self):
        if self._monitor_thread is None:
            return
        self._monitor_stop.set()
        self._monitor_thread.join()
        self._monitor_thread = None

    def MonitorLatest(self, ch):
        '''
        return the last (VMON, IMON) pair read by the monitor on channel ch
        '''
        with self._monitor_lock:
            return self._monitor_latest.get(ch, (float("nan"), float("nan")))

    def _MonitorLoop(self, interval):
        try:
            # one reading every interval, plus a last one when stopped
            while not self._monitor_stop.wait(interval):
                self._MonitorReadAndWrite()
            self._MonitorReadAndWrite()
        finally:
            self._monitor_file.close()

    def _MonitorReadAndWrite(self):
        now = time.time()
        values = {}
        for ch in self._monitor_channels:
            try:
                values[ch] = (self.VoltageReader(ch), self.CurrentReader(ch))
            except Exception as ex:
                print("Current monitor: failed reading PS ch{} ({})".format(ch, ex))
                values[ch] = (float("nan"), float("nan"))
        with self._monitor_lock:
            self._monitor_latest = values

        date = datetime.datetime.fromtimestamp(now).strftime("%Y-%m-%d %H:%M:%S")
        row = [date, "{:.1f}".format(now)]
        for ch in self._monitor_channels:
            row += ["{:.2f}".format(values[ch][0]), "{:.4f}".format(values[ch][1])]
        self._monitor_file.write(",".join(row) + "\n")
        self._monitor_file.flush()
        print("[{}] PS ".format(date) + "  ".join(
            "ch{}: V={:.1f} I={:.4f}uA".format(ch, values[ch][0], values[ch][1]) for ch in self._monitor_channels))
