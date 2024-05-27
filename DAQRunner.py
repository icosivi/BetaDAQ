from BetaDAQ import *
from general import *
import subprocess

editor = GetEditor("gedit")

if __name__ == "__main__":
    print(" \n BetaScope DAQ is created \n")

    mode = ["beta", "ts"]

    print("\n *** Open Configuration file *** \n")
    subprocess.call([editor, "BetaDAQ_Config.ini"])  ##editor

    DAQ = BetaDAQ("BetaDAQ_Config.ini")

    runningMode = raw_input("\nDo you want to current monitor acquisition? [yes, no]: ")
    if "yes" in runningMode:
        DAQ.BetaMeas()
    else:
        print("Ok...but let's keep in touch!")

    print("DAQ is closed")
