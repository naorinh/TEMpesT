#!/usr/bin/env python

# TransForm: Formally Specifying Transistency Models and Synthesizing Enhanced Litmus Tests
# Naorin Hossain, Caroline Trippel, Margaret Martonosi
# ISCA 2020
#
# Copyright (c) 2020 Naorin Hossain
#
# This file is licensed under the GNU General Public License.  See LICENSE for details.

import subprocess
import re
import sys
import os
import getopt
import time

def main(argv):
  indir = ""
  outdir = ""

  usage_string = "\nusage: \t run_ELTs.py [arguments] \
                 \n\nDescription: \tRun all ELTs in a directory. \
                 \n\nArguments: \
                 \n\t-h or --help \t\t\t\t Display this help and exit \
                 \n\t-i or --input <elt_dir> \t\t Path to directory containing input ELT program files\
                 \n\t-o or --output <elt_output_dir> \t\t Path to directory for ELT outputs" ;

  try:
    opts, args = getopt.getopt(argv,"hi:o:",["help","input","output"]);

  except getopt.GetoptError:
    print usage_string;
    sys.exit(1)

  for opt, arg in opts:
    if opt in ("-h", "--help"):
      print usage_string;
      sys.exit()

    elif opt in ("-i", "--input"):
      indir = arg

    elif opt in ("-o", "--output"):
      outdir = arg

  if not os.path.isdir(os.path.expanduser(indir)):
    print "ERROR: select a valid input directory"
    print usage_string;
    sys.exit(1)
 
  if not os.path.isdir(os.path.expanduser(outdir)):
    print "ERROR: select a valid output directory"
    print usage_string;
    sys.exit(1)

  found_error = False
  for file in os.listdir(indir):
    if file.endswith(".c"):
      try: 
        # First, reinitialize PA files.
        cmd = "cp memacc_files/a_init.txt memacc_files/a.txt"
        p = subprocess.Popen(cmd, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True)
        output, error = p.communicate()

        cmd = "cp memacc_files/b_init.txt memacc_files/b.txt"
        p = subprocess.Popen(cmd, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True)
        output, error = p.communicate()

        cmd = "cp memacc_files/c_init.txt memacc_files/c.txt"
        p = subprocess.Popen(cmd, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True)
        output, error = p.communicate()

        cmd = "cp memacc_files/d_init.txt memacc_files/d.txt"
        p = subprocess.Popen(cmd, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True)
        output, error = p.communicate()

        # Compile ELT.
        print("Compiling " + file + "\n")

        cmd = "gcc " + indir + "/" + file + " -o " + indir + "/" + file.replace(".c", ".out") + " -lpthread"
        p = subprocess.Popen(cmd, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True)
        output, error = p.communicate()

        if error:
          if not found_error:
            print "ERROR: the following file(s) are unable to be compiled:"
            found_error = True

        # Run ELT.
        print("Running " + file + "\n")
        tic = time.time()
        cmd = "time ./" + indir + "/" + file.replace(".c", ".out") + " memacc_files/a.txt memacc_files/b.txt memacc_files/c.txt memacc_files/d.txt > " + outdir + "/" + file.replace(".c", ".txt")
        stdout_file = outdir + "/" + file.replace(".c", ".txt")
        # with open(stdout_file, "w") as f:
        #   p = subprocess.Popen(cmd, shell=True, stdin=subprocess.PIPE, stdout=f, stderr=subprocess.PIPE, close_fds=True)
        p = subprocess.Popen(cmd, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True)
        output, error = p.communicate()
        toc = time.time()

        # # store modified PA files.
        # cmd = "cp memacc_files/a.txt memacc_files/a_" + file.replace(".c", ".txt")
        # p = subprocess.Popen(cmd, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True)
        # output, error = p.communicate()

        # cmd = "cp memacc_files/b.txt memacc_files/b_" + file.replace(".c", ".txt")
        # p = subprocess.Popen(cmd, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True)
        # output, error = p.communicate()

        # cmd = "cp memacc_files/c.txt memacc_files/c_" + file.replace(".c", ".txt")
        # p = subprocess.Popen(cmd, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True)
        # output, error = p.communicate()

        # cmd = "cp memacc_files/d.txt memacc_files/d_" + file.replace(".c", ".txt")
        # p = subprocess.Popen(cmd, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True)
        # output, error = p.communicate()

        if error:
          if not found_error:
            print "ERROR: the following file(s) are unable to be compiled:"
            found_error = True

      except OSError as e:
        print "OSError > ",e.errno
        print "OSError > ",e.strerror
        print "OSError > ",e.filename

      elapsed_time = toc - tic
      print("%s took %.3f seconds to run.\n" % (file, elapsed_time))
      print("Done " + file)

  if found_error:
    print usage_string;
    sys.exit(1)
  
  return

if __name__ == "__main__":
   main(sys.argv[1:])
