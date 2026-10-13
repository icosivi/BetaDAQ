'''
DAQ Configuration reader class
'''

import configparser  #ConfigParser per Python2
import os
import sys

class DAQConfig:
    def __init__(self):
        '''
        initializing DAQ configuration parameters
        '''

        self.ScopeName = ""

        #self.VoltageList = []
        
        self.VoltageList_0 = []
        self.VoltageList_1 = []
        self.VoltageList_2 = []
        self.VoltageList_3 = []
        
        self.NumEvent = -1
        self.RunDuration = 0.0 #seconds
        self.TriggerVoltage = ""
        self.RunNumber = ""
        self.DAQDataDir = ""

        self.FileNameList = []
        self.FileNameSuffix = ""

        self.ScopeIP = ""
        self.EnableChannelList = []
        self.TriggerChannel = ""
        self.DUTChannelList = ""
        self.TriggerSetting = []

        self.PSChannelList = []
        self.PSDUTChannel = [] #""
        self.PSTriggerChannel = ""
        self.PSSoftwareComplicance = ""
        self.CurrentMonitorInterval = 300.0 #seconds

        self.DAQMasterDir = ""


    def ReadDAQConfig(self, configFileName):
        configFile = configparser.ConfigParser()
        try:
            configFile.read( configFileName )
            print("DAQ configuration file is read")
        except:
            print("Cannot find DAQ configuration file. Exiting")
            sys.exit(1)

        self.ScopeName = str(configFile["Oscilloscope"]["SCOPE_NAME"])

        self.PSChannelList =  [ int(x) for x in configFile["CAEN_PowerSupply"]["ENABLE_CHANNEL"].split(",") ]
        self.PSDUTChannel =  [ int(x) for x in configFile["CAEN_PowerSupply"]["DUT_CHANNEL"].split(",") ]
        
        try:
            self.PSTriggerChannel = int(configFile["CAEN_PowerSupply"]["TRIGGER_CHANNEL"])
        except:
            print("Trigger channel not set on PS.")

        v_scan_len = int()
        if 0 in self.PSDUTChannel:
            self.VoltageList_0 = [ int(x) for x in configFile["Voltage_Scan"]["VOLTAGE_LIST_0"].split(",") ]
            v_scan_len = len(self.VoltageList_0)
        if 1 in self.PSDUTChannel:
            self.VoltageList_1 = [ int(x) for x in configFile["Voltage_Scan"]["VOLTAGE_LIST_1"].split(",") ]
            v_scan_len = len(self.VoltageList_1)
        if 2 in self.PSDUTChannel:
            self.VoltageList_2 = [ int(x) for x in configFile["Voltage_Scan"]["VOLTAGE_LIST_2"].split(",") ]
            v_scan_len = len(self.VoltageList_2)
        if 3 in self.PSDUTChannel:
            self.VoltageList_3 = [ int(x) for x in configFile["Voltage_Scan"]["VOLTAGE_LIST_3"].split(",") ]
            v_scan_len = len(self.VoltageList_3)
        

        self.NumEvent = int(configFile["Voltage_Scan"]["nEvent"])
        # 0 or empty = no limit. With both limits at 0 the run stops only with Ctrl+C
        self.RunDuration = float(configFile["Voltage_Scan"].get("RUN_DURATION_H", "") or 0) * 3600.0
        self.TriggerVoltage = int(configFile["Trigger_Setting"]["TRIGGER_VOLTAGE"])
        self.RunNumber = str(configFile["File_Name"]["RUN_NUMBER"])
        self.FileNameSuffix = "_trig"+str(self.TriggerVoltage) +"V"

      
        channel_counter = ""
        for i in range(v_scan_len):
            if 0 in self.PSDUTChannel:
                channel_counter=channel_counter+"_Ch0-"+str(self.VoltageList_0[i])+"V"
            if 1 in self.PSDUTChannel:
                channel_counter=channel_counter+"_Ch1-"+str(self.VoltageList_1[i])+"V"
            if 2 in self.PSDUTChannel:
                channel_counter=channel_counter+"_Ch2-"+str(self.VoltageList_2[i])+"V"
            if 3 in self.PSDUTChannel:
                channel_counter=channel_counter+"_Ch3-"+str(self.VoltageList_3[i])+"V"

            self.FileNameList.append( str("Sr_Run"+str(self.RunNumber)+channel_counter+self.FileNameSuffix ) )
            channel_counter = ""

        
        print("File name list is created:")
        print(self.FileNameList)

        self.ScopeIP = str(configFile["Oscilloscope"]["SCOPE_IP_ADDRESS"])
        self.EnableChannelList = [ int(x) for x in configFile["Oscilloscope"]["ENABLE_CHANNEL"].split(",") ]
        self.DUTChannelList = [ int(x) for x in configFile["Oscilloscope"]["DUT_CHANNEL"].split(",") ]
        self.TriggerChannel = int(configFile["Oscilloscope"]["TRIGGER_CHANNEL"])
        self.TriggerSetting = [int(configFile["Oscilloscope"]["TRIGGER_SETTING_CH"]), str(configFile["Oscilloscope"]["TRIGGER_SETTING_EDGE"]), float(configFile["Oscilloscope"]["TRIGGER_SETTING_TH"]), str(configFile["Oscilloscope"]["TRIGGER_SETTING_MODE"])]

        #self.PSChannelList =  [ int(x) for x in configFile["CAEN_PowerSupply"]["ENABLE_CHANNEL"].split(",") ]
        #self.PSDUTChannel =  int(configFile["CAEN_PowerSupply"]["DUT_CHANNEL"])
        #self.PSTriggerChannel = int(configFile["CAEN_PowerSupply"]["TRIGGER_CHANNEL"])
        
        self.PSSoftwareComplicance = float(configFile["CAEN_PowerSupply"]["SOFTWARE_COMPLIANCE"])
        self.CurrentMonitorInterval = float(configFile["CAEN_PowerSupply"].get("CURRENT_MONITOR_INTERVAL", "") or 300)

        self.DAQMasterDir = str(configFile["General_Settting"]["MASTER_PATH"])
        self.DAQDataDir = str(configFile["File_Name"]["PARENT_DIR"])
