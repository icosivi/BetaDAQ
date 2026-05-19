import pyvisa as visa
import time
import numpy as np
from LecroyTRCReader import *

class LecroyScope(object):
    '''
    Class for Lecroy Wavepro 725zi Oscilloscope
    '''

    active_channels = []

    def __init__(self, ip_address):
        '''
        initial a scope object with ethernet connection.
        '''
        self._model = "LECROY"
        if not ip_address:
            print("No ip address")
            return
        print(ip_address)
        rm=visa.ResourceManager("@py")
        print("Using ethernet connection: "),
        self.inst = rm.open_resource("TCPIP0::{}::INSTR".format(ip_address))     #::SOCKET
        #self.inst = rm.open_resource("VICP::{}::INSTR".format(ip_address))     #::SOCKET
        #self.inst = rm.open_resource("VXI0::" + ip_address + "::INSTR")     #::SOCKET
        print(self.inst)
        #self.inst = rm.open_resource("VXI0::1::INSTR")     #::SOCKET
        self.inst.write("*IDN?;")
        self.inst.write_termination = "\n"
        idn = self.inst.read()
        self.inst.read_termination = "\n"
        if "LECROY" in idn:
            print("\nConnected to Lecroy Wavepro 725zi Oscilloscope.\n")
            time.sleep(0.01)
        else:
            print("\nUnable to connect to Lecroy Wavepro 725zi Oscilloscope.\n")
            max_board = 3
            max_retries = 5
            connected = False
            for board in range(max_board + 1):
                for attempt in range(max_retries):
                    print("\n retrying board {} (attempt {}/{})...".format(board, attempt + 1, max_retries))
                    try:
                        self.inst = visa.ResourceManager("@py").open_resource("TCPIP"+ str(board) +"::" + ip_address + "::inst0::INSTR")
                        idn = self.inst.read()
                        if "LECROY" in idn:
                            print("\nConnected to Lecroy Wavepro 725zi Oscilloscope.\n")
                            time.sleep(0.01)
                            connected = True
                            break
                    except Exception as e:
                        print("\nError on board {} attempt {}: {}".format(board, attempt + 1, e))
                    print("\nStill unable to connect to Lecroy Wavepro 725zi Oscilloscope.\n")
                    time.sleep(1)
                if connected:
                    break
            if not connected:
                raise RuntimeError("Could not connect to Lecroy scope at {} after {} boards x {} attempts.".format(ip_address, max_board + 1, max_retries))

        self.inst.timeout = 100000000

        self.inst.write("COMM_FORMAT DEF9,WORD,BIN")
        self.inst.write("COMM_ORDER LO")
        # self.inst.write("SEQ ON, 5, 40e+12")

    #***************************************************************************
    # Private

    #===========================================================================
    def _Set_Screen_Display(self, channel, switch):
        self.inst.write("C{}:TRA {}".format(channel, switch))

    #===========================================================================
    def _Set_Internal_Display(self, channel, switch):
        self.inst.write("C{}:DISP {}".format(channel, switch))

    #===========================================================================
    def _Set_Trigger_Mode(self, channel, mode):
        mode_list = ["AUTO", "NORM", "SINGLE", "STOP"]
        if mode in mode_list:
            self.inst.write("TRig_MoDe {};WAIT;".format(mode))
            self.inst.write("TRSE EDGE,SR,C{},HT,OFF;WAIT;".format(channel))
        else:
            self.inst.write("TRig_MoDe {};WAIT;".format(mode_list[0]))

    #===========================================================================
    def _Set_Trigger_Slope(self, channel, slope):
        slope_list = ["POS", "NEG", "WINDOW"]
        if slope in slope_list:
            self.inst.write("C{}:TRig_SLope {};".format(channel, slope))
        else:
            #take default [0] if slope is not one of the mode in trig_slope
            self.inst.write("C{}:TRig_SLope {};".format(channel, slope_list[0]))

    #===========================================================================
    def _Set_Trigger_Level(self, channel, threshold):
        self.inst.write("C{}:TRig_LeVel {}V;".format(channel, threshold))


    #===========================================================================
    def _Set_Trigger_Level2(self):  ############# !!!!!!!!!!!!!!!
       self.inst.write("C2:TRig_LeVel -0.035V;")


    #===========================================================================
    def _Set_Trigger_Pattern(self):
       self.inst.write("TRig_PAttern C1,H,C2,L,STATE,AND;")   ############# !!!!!!!!!!!!!!!


    #===========================================================================
    def _Set_Trigger_Select(self):
       self.inst.write("TRig_SElect PA,SR,C1,QL,C2,HT,TL,HV,2NS,HV2,2NS;")   ############# !!!!!!!!!!!!!!!


    #***************************************************************************
    # Public

    def Close(self):
        self.inst.close()

    #===========================================================================
    def Set_Channel_Display(self, channel, switch):
        self._Set_Internal_Display(channel, switch)
        self._Set_Screen_Display(channel, switch)

    #===========================================================================
    def Arm_trigger(self, channel_number, slope, threshold, sweep_mode="NORM"):
        '''
        '''
        self._Set_Trigger_Mode(channel_number, sweep_mode)
        self._Set_Trigger_Slope(channel_number, slope)
        self._Set_Trigger_Level(channel_number, threshold)
        #self._Set_Trigger_Level2()    ############# !!!!!!!!!!!!!!!
        #self._Set_Trigger_Select()   ############# !!!!!!!!!!!!!!!
        #self._Set_Trigger_Pattern()  ############# !!!!!!!!!!!!!!!

    #===========================================================================
    def Get_Waveform(self, channels):
        if isinstance(channels, int):
            return self.Get_Waveform([channels])
        elif not isinstance(channels, list):
            raise ValueError("Non-supported channel input. Please feed in list of int of single int.")

        try:
            voltage_list = []  # voltage_list[ch_index][segment_index] -> numpy array
            time_list = []  # time_list[ch_index][segment_index] -> numpy array
            segmentCount = ""  # int
            waveCount = ""  # int

            for ch in channels:
                self.inst.write("C{}:WF?".format(ch))
                binary_stream = self.inst.read_raw()
                wd = trc_reader(binary_stream)

                segmentCount = wd.nominal_subarray_count  # Number of acquired segments
                waveCount = wd.wave_count  # Number of points shown on screen

                if wd.trig_offset is not None:  # Seq. mode
                    voltage_data = []
                    time_data = []
                    n = wd.wave_1.size // wd.trig_offset.size  # Points per segment
                    for i in range(segmentCount):
                        voltage_data.append(wd.wave_1[i*n:(i+1)*n])
                        time_data.append(np.arange(n) * wd.horizontal_interval + wd.trig_offset[i])
                else:  # Realtime mode (i.e. the usual non-sequence mode)
                    voltage_data = [wd.wave_1]
                    l = voltage_data[0].size
                    time_data = [np.arange(l) * wd.horizontal_interval + wd.horizontal_offset]

                voltage_list.append(voltage_data)
                time_list.append(time_data)

            return [time_list, voltage_list, segmentCount, waveCount]

        except ValueError as error:
            print(error)
            return None

    #===========================================================================

    def Wait_For_Next_Trigger(self, timeout = 0.0, trigger_scan = None):
        #self.inst.write("ARM;")
        #self.inst.write("ARM;")#" WAIT;")
        #self.inst.write("ARM; WAIT;")
        #self.inst.write("ARM;")
        #self.inst.write("WAIT;")
        #self.inst.write("ARM;WAIT;") #this one??
        #self.inst.query("ARM;WAIT;")
        if trigger_scan is None:
            return self.inst.query("ARM;WAIT;*OPC?")#.format(str(timeout))) #or this oone??
        else:
            return self.inst.query("TRMD SINGLE;WAIT {};FRTR;*OPC?".format(timeout))
        #self.inst.write("ARM;*OPC?")
