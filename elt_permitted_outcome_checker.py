import sys
import re
import os
import getopt

def main(argv):

    infile = ""
    indir = False
    permdir = ""
    index = ""

    usage_string = "\nusage: \t elt_permitted_outcome_checker.py [arguments] \
                     \n\nDescription: \tCheck if outcome results are permitted. \
                     \n\nArguments: \
                     \n\t-h or --help \t\t\t\t Display this help and exit \
                     \n\t-i or --input <results> \t\t File/directory containing outcomes \
                     \n\t-d or --directory \t\t Indicates input is a directory \
                     \n\t-p or --permitted <directory> \t\t Directory for permitted outcomes \
                     \n\t-x or --index <file> \t\t File for index of ELTs";

    try:
        opts, args = getopt.getopt(argv,"hi:dp:x:",["help","input","directory","permitted","index"]);

    except getopt.GetoptError:
        print usage_string;
        sys.exit(1)

    for opt, arg in opts:
        if opt in ("-h", "--help"):
            print usage_string;
            sys.exit()

        elif opt in ("-i", "--input"):
            infile = arg

        elif opt in ("-d", "--directory"):
            indir = True
        elif opt in ("-p", "--permitted"):
            permdir = arg
        elif opt in ("-x", "--index"):
            index = arg

    if not (os.path.isfile(os.path.expanduser(infile)) or os.path.isdir(os.path.expanduser(infile))):
        print "ERROR: select a valid input file/directory"
        print usage_string;
        sys.exit(1)

    if not os.path.isdir(os.path.expanduser(permdir)):
        print "ERROR: invalid permitted outcome directory"
        print usage_string;
        sys.exit(1)

    if indir:
        for outfile in os.listdir(infile):
            outfile_path = infile + "/" + outfile
            with open(outfile_path, 'r') as fout:
                if "ghost" in outfile:
                    outfile_re = re.search("ghost_ELT([0-9]+).txt", outfile)
                else:
                    outfile_re = re.search("sys_ELT([0-9]+)(_?[a|b|c|d]*).txt", outfile)
                elt_num = outfile_re.group(1)
                elt_num_len = len(elt_num)
                if "sys" in outfile:
                    pattern = outfile_re.group(2)
                elt_hash = ""
                outputs = ""
                skip_file = False

                # with open("./ELT_exclusion_list.txt", "r") as sfile:
                #     for line in sfile:
                #         if outfile.replace("ghost", "user") in line:
                #             skip_file = True
                #             break
                # sfile.close()

                if not skip_file:
                    with open(index, "r") as ifile:
                        for line in ifile:
                            if line[0:elt_num_len] == elt_num:
                                beg_of_line = elt_num + ": "
                                elt_hash = line.split(beg_of_line)[1][:-1]
                                break
                    ifile.close()

                    permitted_file = "./" + permdir + "/" + elt_hash + ".txt"
                    if "sys" in outfile:
                        permitted_file = "./" + permdir + "/" + elt_hash + pattern + ".txt"

                    for line in fout:
                        if line == "": #EOF
                            break

                        if "Outputs: " in line:
                            outputs = line.replace("Outputs", "Read values")
                            nextline = next(fout)
                            if "sys" in outfile:
                                paline = next(fout)
                            count = next(fout)

                            with open(permitted_file, "r") as pfile:
                                forbidden_outcome = True
                                for pline in pfile:
                                    if pline == outputs:
                                        if nextline == next(pfile):
                                            if "sys" in outfile:
                                                if paline == next(pfile):
                                                    forbidden_outcome = False
                                                    break
                                            else:
                                                forbidden_outcome = False
                                                break

                                if forbidden_outcome:
                                    print("Forbidden outcome observed%s for %s: %s\n" % (count, outfile, elt_hash))
                            pfile.close()
            fout.close()
    else:
        outfile_path = infile
        with open(outfile_path, 'r') as fout:
            if "ghost" in infile:
                outfile_re = re.search("ghost_ELT([0-9]+).txt", infile)
            else:
                outfile_re = re.search("sys_ELT([0-9]+)(_?[a|b|c|d]*).txt", infile)
            elt_num = outfile_re.group(1)
            elt_num_len = len(elt_num)
            if "sys" in outfile:
                pattern = outfile_re.group(2)
            elt_hash = ""
            outputs = ""
            skip_file = False

            # with open("./ELT_exclusion_list.txt", "r") as sfile:
            #     for line in sfile:
            #         if outfile in line:
            #             skip_file = True
            #             break
            # sfile.close()

            if not skip_file:
                with open(index, "r") as ifile:
                    for line in ifile:
                        if line[0:elt_num_len] == elt_num:
                            beg_of_line = elt_num + ": "
                            elt_hash = line.split(beg_of_line)[1][:-1]
                            break
                ifile.close()

                permitted_file = "./" + permdir + "/" + elt_hash + ".txt"
                if "sys" in infile:
                    permitted_file = "./" + permdir + "/" + elt_hash + pattern + ".txt"

                for line in fout:
                    if line == "": #EOF
                        break

                    if "Outputs: " in line:
                        outputs = line.replace("Outputs", "Read values")
                        nextline = next(fout)
                        if "sys" in infile:
                            paline = next(fout)

                        with open(permitted_file, "r") as pfile:
                            forbidden_outcome = True
                            for pline in pfile:
                                if pline == outputs:
                                    if nextline == next(pfile):
                                        if "sys" in infile:
                                            if paline == next(pfile):
                                                forbidden_outcome = False
                                                break
                                        else:
                                            forbidden_outcome = False
                                            break

                            if forbidden_outcome:
                                print("Forbidden outcome observed for %s: %s\n" % (infile, elt_hash))
                        pfile.close()
        fout.close()

if __name__ == "__main__":
   main(sys.argv[1:])