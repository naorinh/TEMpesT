import sys
import re
import os

if os.path.isdir(os.path.expanduser(sys.argv[1])):
    for outfile in os.listdir(sys.argv[1]):
        outfile_path = sys.argv[1] + "/" + outfile
        with open(outfile_path, 'r') as fout:
            outcomes = {}
            for line in fout:
                if "Outputs:" in line:
                    nextline = next(fout)
                    if "ghost" in outfile:
                        outcome = line + nextline
                    else:
                        paline = next(fout)
                        outcome = line + nextline + paline
                    if outcome in outcomes:
                        outcomes[outcome] += 1
                    else:
                        outcomes[outcome] = 1

            countfile_path = sys.argv[2] + "/" + outfile
            with open(countfile_path, 'w') as fcount:
                for outcome in outcomes:
                    fcount.write("%s: %d\n" % (outcome, outcomes[outcome]))
            fcount.close()
        fout.close()