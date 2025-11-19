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

        PowerSupply = PowerSupplyProducer( self.configFile )

        
        if self.configFile.PSTriggerChannel in {0,1,2,3}: 
            PowerSupply.SetVoltage(self.configFile.PSTriggerChannel, self.configFile.TriggerVoltage)
        
        iter_time = self.configFile.IterTime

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
                loop_time = start_time
                last_time = start_time
                event = 0
                fail_counter = 0
                current_lst = []
                voltage_lst = []
                try:
                    #  !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!! #
                    #while event < self.configFile.NumEvent:
                    #while event < 10:
                    loop_bool = True
                    while loop_bool:  #--> run for a certain period of time (in seconds)
                    #while True:  #--> for continuosus running
                        
                        #Scope.WaitForTrigger()
                        if event==0 or event%100==0:
                        #if True:
                            print("pass wait")

                        outROOTFile.i_timestamp[0] = time.time() - s_time
    
                        #if event==0 or event%100==0:
                            #current_lst = PowerSupply.CurrentReader( self.configFile.PSDUTChannel ) #0
                        #outROOTFile.i_current[0] = current_lst

                        #if event==0 or event%10==0:
                        #if event==0:
                        if True:
                            outROOTFile.i_current.clear()
                            outROOTFile.v_bias.clear()
                            del current_lst[:]
                            del voltage_lst[:]
                            if 0 in self.configFile.PSDUTChannel:
                                cur = PowerSupply.CurrentReader(0)
                                volt = PowerSupply.VoltageReader(0)
                                current_lst.append(cur)
                                voltage_lst.append(volt) 
                                print("PS ch0: Current="+str(cur)+" Voltage="+str(volt)+"\n")
                            if 1 in self.configFile.PSDUTChannel:
                                cur = PowerSupply.CurrentReader(1)
                                volt = PowerSupply.VoltageReader(1)
                                current_lst.append(cur)
                                voltage_lst.append(volt) 
                                print("PS ch1: Current="+str(cur)+" Voltage="+str(volt)+"\n")
                            if 2 in self.configFile.PSDUTChannel:
                                cur = PowerSupply.CurrentReader(2)
                                volt = PowerSupply.VoltageReader(2)
                                current_lst.append(cur)
                                voltage_lst.append(volt) 
                                print("PS ch2: Current="+str(cur)+" Voltage="+str(volt)+"\n")
                            if 3 in self.configFile.PSDUTChannel:
                                cur = PowerSupply.CurrentReader(3)
                                volt = PowerSupply.VoltageReader(3)
                                current_lst.append(cur)
                                voltage_lst.append(volt) 
                                print("PS ch3: Current="+str(cur)+" Voltage="+str(volt)+"\n")
                        
                            for ch in range(len(self.configFile.PSDUTChannel)):
                                outROOTFile.i_current.push_back(current_lst[ch])
                                outROOTFile.v_bias.push_back(voltage_lst[ch])
    
                        event += 1

                        outROOTFile.Fill()
                        gc.collect()
                        if(event%100==0):
                            date = datetime.datetime.now()
                            print("[{}] Saved event on local disk : {}".format(str(date), event))
                        loop_time = time.time() - last_time
                        time.sleep(max(0, iter_time - loop_time))
                        last_time = time.time()
                        loop_bool = (self.configFile.NumEvent <= 0 or event < self.configFile.NumEvent) and (self.configFile.CycleTime <= 0 or (last_time - start_time) / 60 < self.configFile.CycleTime)

                except KeyboardInterrupt:
                    pass
                finally:
                    outROOTFile.Close()
                
                #currentAfter = PowerSupply.CurrentReader( self.configFile.PSDUTChannel )
                #current_file.write("{}:{}:{}\n".format(self.configFile.VoltageList[i], "After", currentAfter))
                end_time = time.time()
                elapsed_time = end_time-start_time
                HH = int(elapsed_time // 3600)
                MM = int((elapsed_time % 3600) // 60)
                SS = int((elapsed_time % 60))
                print("Duration = {:02d}:{:02d}:{:02d} \t Total events = {}".format(HH,MM,SS,event))
                print("Rate = {:.2f}/s".format(self.configFile.NumEvent/(elapsed_time)))
            else:
                print("Voltage does not match!")

        #current_file.close()
        PowerSupply.Close()
