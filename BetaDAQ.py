from DAQConfigReader import *
from DAQProducer import *
from Data_Path_Setup import *
from ROOTClass import *
from general import *
import datetime
import time
import subprocess
import shutil
import numpy as np

class BetaDAQ:
    def __init__(self, configFileName ):
        self.configFile = DAQConfig()
        self.configFile.ReadDAQConfig( configFileName )

    def _RunFinished(self, event, start_time):
        if self.configFile.NumEvent > 0 and event >= self.configFile.NumEvent:
            return True
        if self.configFile.RunDuration > 0 and time.time() - start_time >= self.configFile.RunDuration:
            return True
        return False

    def BetaMeas(self):
        MASTER_PATH = self.configFile.DAQMasterDir
        PARENT_DIR = self.configFile.DAQDataDir
        Setup_Data_Folder( self.configFile.DAQMasterDir, self.configFile.DAQDataDir, self.configFile.RunNumber )
        CURRENT_FILE = Setup_Imon_File( self.configFile.RunNumber )
        CURRENT_FILE = Check_Imon_File( CURRENT_FILE )

        #current_file = open(CURRENT_FILE, "w")

        #descriptionFile = raw_input("\n Create description file?[y/n]: ")
        #if "y" in descriptionFile:
        #    editor = GetEditor("gedit")
        #    CreateDescription( self.configFile.RunNumber )
        #    subprocess.call([editor, "Sr_Run_" + str(self.configFile.RunNumber) + "_Description.ini"])
        #else:
        #    pass
        #shutil.copy("Sr_Run_" + str(self.configFile.RunNumber) + "_Description.ini",  "/home/daq/Desktop/BetaDAQ")

        Scope = ScopeProducer( self.configFile )
        PowerSupply = PowerSupplyProducer( self.configFile )

        try:
            if self.configFile.PSTriggerChannel in {0,1,2,3}:
                PowerSupply.SetVoltage(self.configFile.PSTriggerChannel, self.configFile.TriggerVoltage)

            for i in range(len(self.configFile.FileNameList)):

                V_check = []

                #PowerSupply.SetVoltage( self.configFile.PSDUTChannel, self.configFile.VoltageList[i] )
                #V_Check = PowerSupply.ConfirmVoltage( self.configFile.PSDUTChannel, self.configFile.VoltageList[i] )

                if 0 in self.configFile.PSDUTChannel:
                    PowerSupply.SetVoltage( 0, self.configFile.VoltageList_0[i] )
                    V_check.append(PowerSupply.ConfirmVoltage( 0, self.configFile.VoltageList_0[i] ))

                if 1 in self.configFile.PSDUTChannel:
                    PowerSupply.SetVoltage( 1, self.configFile.VoltageList_1[i] )
                    V_check.append(PowerSupply.ConfirmVoltage( 1, self.configFile.VoltageList_1[i] ))

                if 2 in self.configFile.PSDUTChannel:
                    PowerSupply.SetVoltage( 2, self.configFile.VoltageList_2[i] )
                    V_check.append(PowerSupply.ConfirmVoltage( 2, self.configFile.VoltageList_2[i] ))

                if 3 in self.configFile.PSDUTChannel:
                    PowerSupply.SetVoltage( 3, self.configFile.VoltageList_3[i] )
                    V_check.append(PowerSupply.ConfirmVoltage( 3, self.configFile.VoltageList_3[i] ))

                if all(V_check):
                    dataFileName = self.configFile.FileNameList[i]+".root"
                    outROOTFile = ROOTFileOutput(dataFileName, self.configFile.EnableChannelList, self.configFile.PSDUTChannel )

                    start_time = time.time()
                    s_time = start_time
                    looping_time = start_time
                    event = 0
                    fail_counter = 0

                    outROOTFile.i_current.clear()
                    outROOTFile.v_bias.clear()
                    outROOTFile.i_current.resize(len(self.configFile.PSDUTChannel), 0.0)
                    outROOTFile.v_bias.resize(len(self.configFile.PSDUTChannel), 0.0)

                    # From here until StopCurrentMonitor() only the monitor thread talks to the CAEN
                    print("Current monitor every {}s on PS channels {} -> {}".format(self.configFile.CurrentMonitorInterval, self.configFile.PSChannelList, CURRENT_FILE))

                    try:
                        PowerSupply.StartCurrentMonitor(self.configFile.PSChannelList, CURRENT_FILE, self.configFile.CurrentMonitorInterval)
                        date = datetime.datetime.now()
                        print("[{}] Ready for data taking (nEvent={}, duration={}h)".format(str(date), self.configFile.NumEvent, self.configFile.RunDuration/3600.0))

                        while not self._RunFinished(event, start_time):

                            Scope.WaitForTrigger()

                            outROOTFile.i_timestamp[0] = time.time() - s_time

                            # Latest monitor reading, same order as PSDUTChannel
                            for k, ps_ch in enumerate(self.configFile.PSDUTChannel):
                                outROOTFile.v_bias[k], outROOTFile.i_current[k] = PowerSupply.MonitorLatest(ps_ch)

                            try:
                                waveData = Scope.GetWaveform( self.configFile.EnableChannelList )
                                if len(waveData) == 0:
                                    raise RuntimeError("empty waveData...")
                                elif len(waveData[0]) != len(self.configFile.EnableChannelList ):
                                    raise RuntimeError("waveData and channel mismatch")

                                # waveData = [time, voltage, seg_count, points_on_screen_count]
                                # voltage[ch_index][seg_index][point_index] (same for time)
                                for seg in range(len(waveData[0][0])):
                                    for ch in range(len(self.configFile.EnableChannelList)):
                                        # TODO Use memcpy on waveData[1][ch][seg].data and waveData[0][ch].data
                                        # outROOTFile.w.resize(waveData[1][ch][seg][j].size)  # TODO Remove the clear in outROOTFile.Fill()
                                        # outROOTFile.t.resize(waveData[0][ch][seg][j].size)  # TODO Remove the clear in outROOTFile.Fill()
                                        # ROOT.std.memcpy(outROOTFile.w[j].data(), waveData[1][ch][seg], waveData[1][ch][seg].nbytes)
                                        # ROOT.std.memcpy(outROOTFile.t[j].data(), waveData[0][ch][seg], waveData[0][ch][seg].nbytes)
                                        for j in range( len(waveData[0][ch][seg]) ):
                                            outROOTFile.w[ch].push_back( float(waveData[1][ch][seg][j]) )
                                            outROOTFile.t[ch].push_back( waveData[0][ch][seg][j] )
                                    outROOTFile.Fill()  # This also clears the w and t vectors

                                    if event%1000==0:
                                        date = datetime.datetime.now()
                                        print("[{}] Saved event on local disk : {}".format(str(date), event))

                                    event += 1

                                    if self.configFile.NumEvent > 0 and event >= self.configFile.NumEvent:
                                        break

                            except Exception as ex:
                                fail_counter += 1
                                print("failed getting data ({}). {}".format(ex, fail_counter))
                                if fail_counter == 1000:
                                    break

                    except KeyboardInterrupt:
                        print("Acquisition interrupted by user.")
                    finally:
                        outROOTFile.Close()
                        PowerSupply.StopCurrentMonitor()

                    end_time = time.time()
                    print("{} events in {:.1f} min, Rate = {}/s".format(event, (end_time-start_time)/60.0, event/(end_time-start_time)))
                else:
                    print("Voltage does not match!")

        finally:
            #current_file.close()
            PowerSupply.Close()
