import pyvisa as visa 

rm = visa.ResourceManager("@py")
#visa.log_to_screen()
#print(rm.list_resources())
resources = rm.list_resources()
#print(resources)
my_instrument = rm.open_resource(resources[2])    #'ASRL/dev/ttyACM0::INSTR'   resources[0]


# read current here
print( "Ch0 STATUS: "+my_instrument.query("$BD:06,CMD:MON,CH:0,PAR:STAT") )
print( "Ch0 VMON: "+my_instrument.query("$BD:06,CMD:MON,CH:0,PAR:VMON") )
print( "Ch1 STATUS: "+my_instrument.query("$BD:06,CMD:MON,CH:1,PAR:STAT") )
print( "Ch1 VMON: "+my_instrument.query("$BD:06,CMD:MON,CH:1,PAR:VMON") )
#print( "Ch1 Iset: "+my_instrument.query("$BD:06,CMD:MON,CH:1,PAR:ISET") )
print( "Ch2 STATUS: "+my_instrument.query("$BD:06,CMD:MON,CH:2,PAR:STAT") )
print( "Ch2 VMON: "+my_instrument.query("$BD:06,CMD:MON,CH:2,PAR:VMON") )
print( "Ch3 STATUS: "+my_instrument.query("$BD:06,CMD:MON,CH:3,PAR:STAT") )
print( "Ch3 VMON: "+my_instrument.query("$BD:06,CMD:MON,CH:3,PAR:VMON") )
# other stuff...
#my_instrument.write_termination='\r'
#my_instrument.read_termination='\r'
#inst = rm.open_resource("TCPIP0::{}::INSTR".format("169.254.35.23"))     #::SOCKET   
#inst.write_termination = "\n"
#read_termination = "\n"
#print(inst.query('*IDN?'))
#inst.close()
