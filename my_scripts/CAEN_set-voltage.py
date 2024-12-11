import pyvisa as visa
import time
import sys,os

rm = visa.ResourceManager("@py")
#visa.log_to_screen()
#print(rm.list_resources())
resources = rm.list_resources()
#print(resources)
my_instrument = rm.open_resource(resources[0])    #'ASRL/dev/ttyACM0::INSTR'   resources[0]

channel = 2
voltage = 230

# set voltage here
my_instrument.query("$BD:06,CMD:SET,CH:{},PAR:ON".format(channel))
#my_instrument.query("$BD:06,CMD:SET,CH:{},PAR:OFF".format(channel))  #turn off PS channel
my_instrument.query("$BD:06,CMD:SET,CH:{},PAR:VSET,VAL:{}".format(channel,voltage))

V_now = 0
print( "VMON: "+my_instrument.query("$BD:06,CMD:MON,CH:{},PAR:VMON".format(channel)) )
while abs(float(V_now)- voltage)>2:   #1.0
	print("Ramping voltage... {}".format( my_instrument.query("$BD:06,CMD:MON,CH:{},PAR:VMON".format(channel)) )+"Set Voltage:{}".format(voltage)+"\n")
	print("Current... {}".format( my_instrument.query("$BD:06,CMD:MON,CH:{},PAR:IMON".format(channel)) )+"\n")
	sys.stdout.flush()
	V_now = my_instrument.query("$BD:06,CMD:MON,CH:{},PAR:VMON".format(channel))
	V_now = V_now.split(",")
	V_now = V_now[2].split(":")
	V_now = V_now[1]
	time.sleep(3)
print( "Finished, the voltage now is {}".format( my_instrument.query("$BD:06,CMD:MON,CH:{},PAR:VMON".format(channel)) ) )
print("\n")


# other stuff...
#my_instrument.write_termination='\r'
#my_instrument.read_termination='\r'
#inst = rm.open_resource("TCPIP0::{}::INSTR".format("169.254.35.23"))     #::SOCKET   
#inst.write_termination = "\n"
#read_termination = "\n"
#print(inst.query('*IDN?'))
#inst.close()
