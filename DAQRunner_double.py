from BetaDAQ import *
from general import *
import subprocess

editor = GetEditor("gedit")

if __name__ == "__main__":
    print(" \n BetaScope DAQ is created \n")

    mode = ["beta", "ts"]

    print("\n *** Open Configuration file *** \n")
    #subprocess.call([editor, "BetaDAQ_Config.ini"])  ##editor

    DAQ = BetaDAQ("BetaDAQ_Config_Test.ini")

    runningMode = raw_input("\nDo you want to start beta acquisition? [yes, no]: ")
    if "yes" in runningMode:
        DAQ.BetaMeas()
    else:
        print("Ok...but let's keep in touch!")

    print("DAQ is closed")
   
    print(" \n BetaScope DAQ is created \n")

    mode = ["beta", "ts"]

    print("\n *** Open Configuration file *** \n")
    #subprocess.call([editor, "BetaDAQ_Config.ini"])  ##editor

    DAQ = BetaDAQ("BetaDAQ_Config_Test2.ini")
    DAQ.BetaMeas()
    print("DAQ is closed")

