import ROOT
from array import array

class ROOTFileOutput():
    def __init__(self, fileName, branch_list, ps_list, opt=None):
        self.tfile = ROOT.TFile( fileName, "RECREATE", "8")
        self.ttree = ROOT.TTree( "wfm", "recorded waveform(remote mode)")
        self.w = []
        self.t = []
        self.i_current = []
        self.v_bias = []
        self.i_timestamp = array( "d", [0] )
        
        #self.i_current = array( "d", [0] )

        #self.i_current0 = array( "d", [0] )
        #self.i_current1 = array( "d", [0] )
        #self.i_current2 = array( "d", [0] )
        #self.i_current3 = array( "d", [0] )

        #self.bias_v0 = array( "d", [0] )
        #self.bias_v1 = array( "d", [0] )
        #self.bias_v2 = array( "d", [0] )
        #self.bias_v3 = array( "d", [0] )

        self.threshold_level = array("d", [0])
        if opt is None:
            pass
        elif "Threshold_scan" in opt:
            self.ttree.Branch( "threshold_level", self.threshold_level, "threshold_level/D" )
        else:
            pass
        self.ttree.Branch( "i_timestamp", self.i_timestamp, "i_timestamp/D" )

        #self.ttree.Branch( "i_current0", self.i_current0, "i_current0/D" )
        #self.ttree.Branch( "i_current1", self.i_current1, "i_current1/D" )
        #self.ttree.Branch( "i_current2", self.i_current2, "i_current2/D" )
        #self.ttree.Branch( "i_current3", self.i_current3, "i_current3/D" )

        for i in range(len(branch_list)):
            self.w.append( ROOT.std.vector("double")() )
            self.t.append( ROOT.std.vector("double")() )
            self.ttree.Branch( "w{}".format(branch_list[i]), self.w[i] )
            self.ttree.Branch( "t{}".format(branch_list[i]), self.t[i] )

        for j in range(len(ps_list)):
            self.i_current.append( ROOT.std.vector("double")() )
            self.v_bias.append( ROOT.std.vector("double")() )
            self.ttree.Branch( "I{}".format(ps_list[j]), self.i_current[j] )
            self.ttree.Branch( "V{}".format(ps_list[j]), self.v_bias[j] )

    def Fill(self):
        self.ttree.Fill()
        for b in self.w:
            b.clear()
        for b in self.t:
            b.clear()
        for b in self.i_current:
            b.clear()
        for b in self.v_bias:
            b.clear()

    def Close(self):
        self.tfile.Write()
        self.tfile.Close()
