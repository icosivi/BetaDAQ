from DAQConfigReader import *
from DAQProducer import *
from Data_Path_Setup import *
from ROOTClass import *
from general import *
import gc
import datetime
import time
import subprocess
import shutil
import numpy as np

class BetaDAQ:
    def __init__(self, configFileName ):
        self.configFile = DAQConfig()
        self.configFile.ReadDAQConfig( configFileName )

    def BetaMeas(self ):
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
                print("Ready for data taking")

                start_time = time.time()
                s_time = start_time
                looping_time = start_time
                event = 0
                fail_counter = 0

                current_100cycle = []
                voltage_100cycle = []
                try:
                    #  !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!! #
                    while event < self.configFile.NumEvent:
                    #while (looping_time-start_time) < 100000:  #--> run for a certain period of time (in seconds)
                    #while True  #--> for continuosus running
                        
                        Scope.WaitForTrigger()
    
                        if event==0 or event%100==0:
                            print("pass wait")

                        outROOTFile.i_timestamp[0] = time.time() - s_time
                        #print("Rate = {}/s".format(event/(time.time()-start_time)))
    
                        #if event==0 or event%100==0:
                            #current_100cycle = PowerSupply.CurrentReader( self.configFile.PSDUTChannel ) #0
                        #outROOTFile.i_current[0] = current_100cycle

                        if event==0 or event%1000==0:
                        #if event==0:
                            outROOTFile.i_current.clear()
                            outROOTFile.v_bias.clear()
                            del current_100cycle[:]
                            del voltage_100cycle[:]
                            if 0 in self.configFile.PSDUTChannel:
                                current_100cycle.append( PowerSupply.CurrentReader(0) )
                                voltage_100cycle.append( PowerSupply.VoltageReader(0) ) 
                                print("PS ch0: Current="+str(PowerSupply.CurrentReader(0))+" Voltage="+str(PowerSupply.VoltageReader(0))+"\n")
                            if 1 in self.configFile.PSDUTChannel:
                                current_100cycle.append( PowerSupply.CurrentReader(1) ) 
                                voltage_100cycle.append( PowerSupply.VoltageReader(1) )
                                print("PS ch1: Current="+str(PowerSupply.CurrentReader(1))+" Voltage="+str(PowerSupply.VoltageReader(1))+"\n")
                            if 2 in self.configFile.PSDUTChannel:
                                current_100cycle.append( PowerSupply.CurrentReader(2) ) 
                                voltage_100cycle.append( PowerSupply.VoltageReader(2) )
                                print("PS ch2: Current="+str(PowerSupply.CurrentReader(2))+" Voltage="+str(PowerSupply.VoltageReader(2))+"\n")
                            if 3 in self.configFile.PSDUTChannel:
                                current_100cycle.append( PowerSupply.CurrentReader(3) )  
                                voltage_100cycle.append( PowerSupply.VoltageReader(3) )    
                                print("PS ch3: Current="+str(PowerSupply.CurrentReader(3))+" Voltage="+str(PowerSupply.VoltageReader(3))+"\n")             
                        
                            for ch in range(len(self.configFile.PSDUTChannel)):
                                outROOTFile.i_current.push_back(current_100cycle[ch])
                                outROOTFile.v_bias.push_back(voltage_100cycle[ch])
    
                        event += 1

                        waveData = ""

                        try:
                            waveData = Scope.GetWaveform( self.configFile.EnableChannelList )
                        except:
                            event -= 1
                            fail_counter += 1
                            print("fail getting data. {}".format(fail_counter))
                            if fail_counter == 1000:
                                break
                            else:
                                continue
    
                        if len(waveData) == 0:
                            event -= 1
                            print("empyt waveData...Please report this issue")
                            continue
                        elif len(waveData[0]) != len(self.configFile.EnableChannelList ):
                            event -= 1
                            print("waveData and channel mismatch, Please report this issue")
                            continue
                        else:
                            pass
    
                        for ch in range(len(self.configFile.EnableChannelList)):
                            for j in range( len(waveData[0][ch]) ):
                                outROOTFile.w[ch].push_back( float(waveData[1][ch][j]) )
                                outROOTFile.t[ch].push_back( waveData[0][ch][j] )
                        outROOTFile.Fill()
                        waveData = []
                        waveData = ""
                        gc.collect()
                        looping_time = time.time()
                        if(event%1000==0):
                            date = datetime.datetime.now()
                            print("[{}] Saved event on local disk : {}".format(str(date), event))

                except KeyboardInterrupt:
                    pass
                        
                outROOTFile.Close()
                #currentAfter = PowerSupply.CurrentReader( self.configFile.PSDUTChannel )
                #current_file.write("{}:{}:{}\n".format(self.configFile.VoltageList[i], "After", currentAfter))
                end_time = time.time()
                print("Rate = {}/s".format(self.configFile.NumEvent/(end_time-start_time)))
            else:
                print("Voltage does not match!")

        #current_file.close()
        PowerSupply.Close()
