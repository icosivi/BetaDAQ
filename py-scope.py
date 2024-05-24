import pyvisa as visa 



rm=visa.ResourceManager("@py")
lecroy=rm.open_resource("TCPIP0::192.84.137.149::inst0::INSTR")     # 192.84.128.5
#lecroy.write("*IDN?;")
lecroy.timeout=5000
lecroy.clear()

lecroy.write("COMM_HEADEROFF")
lecroy.write(r"""vbs'app.settodefaultsetup'""")

r=lecroy.query(r"""vbs?'return=app.WaitUntilIdle(5)'""")

lecroy.write(r"""vbs'app.acquisition.triggermode="stopped"'""")

lecroy.write(r"""vbs'app.acquisition.trigger.edge.level=20'""")
lecroy.write(r"""vbs'app.acquisition.triggermode="single"'""")
lecroy.write(r"""vbs'app.acquisition.horizontal.maximize="100"'""")

lecroy.write(r"""vbs'app.measure.clearall'""")
lecroy.write(r"""vbs'app.measure.clearsweeps'""")

lecroy.write(r"""vbs'app.measure.showmeasure=true'""")
lecroy.write(r"""vbs'app.measure.statson=true'""")
lecroy.write(r"""vbs'app.measure.p1.view=true'""")
lecroy.write(r"""vbs'app.measure.p1.paramengine="0.1"'""")
lecroy.write(r"""vbs'app.measure.p1.source1="C2"'""")


for i in range(0,10):
	r=lecroy.query(r"""vbs?'return=app.acquisition.acquire( 0.1,True)'""")
	r=lecroy.query(r"""vbs?'return=app.WaitUntilIdle(5)'""")
	if r==0:
		print "TimeoutfromWaitUntilIdle,return={0}".format(r)

meas=lecroy.query(r"""vbs?'return=app.measure.p1.out.result.value'""")
print "meas={0}".format(meas)

lecroy.close()
rm.close()