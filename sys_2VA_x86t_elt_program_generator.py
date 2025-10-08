#!/usr/bin/env python

# run with ./user_ELT_program_generator <list of TransForm output files>

import sys
import re
import os
import getopt

# data that will be written during ELT. start at 3 because x and y pages will be filled with 1s and 2s.
curr_data = 5
outdir = ""

def generate_ELT_program(test_number, threads, pattern):
    global outdir
    global curr_data

    f = open("./" + outdir + "/sys_ELT%d_%s%s.c" % (test_number, pattern[0], pattern[1]), "w")

    # write headers
    f.write("#include <stdio.h>\n")
    f.write("#include <stdlib.h>\n")
    f.write("#include <unistd.h>\n")
    f.write("#include <pthread.h>\n")
    f.write("#include <stdarg.h>\n")
    f.write("#include <time.h>\n")
    f.write("#include <stdbool.h>\n")
    f.write("#include <signal.h>\n")
    f.write("#include <fcntl.h>\n")
    f.write("#include <sys/shm.h>\n")
    f.write("#include <sys/wait.h>\n\n")
    f.write("#include <sys/mman.h>\n\n")
    f.write("#include <sys/stat.h>\n\n")

    f.write("#define CHARS_ON_PAGE 4096\n")
    f.write("#define INTS_ON_PAGE 1024\n")
    f.write("#define CHARS_ON_CACHELINE 64\n")
    f.write("#define INTS_ON_CACHELINE 16\n")
    f.write("#define MAX_THREADS 32\n")
    f.write("#define ITERATIONS 10000\n")
    f.write("#define ELT_THREADS %d\n" % len(threads))
    f.write("#define RAM_SIZE 8589934592\n")
    f.write("#define NUM_CORES 4\n\n")

    total_loads = 0
    for thread in threads:
        for instr in thread:
            if instr[0] == "R":
                total_loads += 1
    if total_loads > 4:
        raise Exception("More than 4 Reads in ELT#%d." % test_number)

    # shared memory
    f.write("// shared memory\n")
    f.write("int *x;\n")
    f.write("int *y;\n")
    f.write("int *z[RAM_SIZE/2/INTS_ON_PAGE];\n")
    f.write("int *outputs;\n")
    f.write("int a_fd, b_fd, c_fd, d_fd;\n")
    f.write("static int test_number = %d;\n" % test_number)
    f.write("pthread_barrier_t barr, barr2;\n")
    f.write("int shmid;\n")
    f.write("int shmid2;\n")
    f.write("int *print_counter;\n")
    f.write("int *kill_sig;\n")
    f.write("int child_counter;\n")
    f.write("key_t key = 12345;\n")
    f.write("key_t kill_key = 6789;\n")
    f.write("bool pretest = true;\n")
    f.write("bool stress = true;\n\n")

    # ELT threads
    output_reg_counter = 0

    for thread_number, thread in enumerate(threads):
        f.write("void *T%d(void *vargp)\n" % thread_number)
        f.write("{\n")

        # get access index variable
        f.write("\t// Get access index\n")
        f.write("\tint access_index = (intptr_t) vargp;\n\n")

        # pretest
        f.write("\tif (pretest)\n")
        f.write("\t{\n")
        f.write("\t\t// pretest - 100 iterations as in Jake's OOPSLA paper\n")
        f.write("\t\tint num_pages = RAM_SIZE/2/INTS_ON_PAGE;\n")
        f.write("\t\tfor (int k = 0; k < 100; k++)\n")
        f.write("\t\t{\n")
        f.write("\t\t\tint ptr = rand() % num_pages;\n")
        f.write("\t\t\tint index = rand() % INTS_ON_PAGE;\n")
        f.write("\t\t\tint result = z[ptr][index];\n")
        f.write("\t\t}\n")
        f.write("\t}\n\n")

        # barrier
        f.write("\tpthread_barrier_wait(&barr);\n\n")

        # ELT
        f.write("\t// assembly syntax: $ indicates number, % refers to parameters, first set after : is output, second set is input, third set is \"clobber\" (cc for flags, memory for memory changes)\n")

        for instr in thread:
            instr_type = instr[0]
            if instr_type == "R":
                var = instr[1]
                output_reg = ""
                if output_reg_counter == 0:
                    output_reg = "eax"
                elif output_reg_counter == 1:
                    output_reg = "ebx"
                elif output_reg_counter == 2:
                    output_reg = "ecx"
                elif output_reg_counter == 3:
                    output_reg = "edx"
                else:
                    raise Exception("More than 4 Reads in ELT#%d." % test_number)
                f.write("\tasm volatile(\"movl %%[%s_mem],%%[%s]\\n\" : [%s] \"=&r\" (outputs[%d]) : [%s_mem] \"m\" (%s[access_index]) : \"memory\");\n" % (var, output_reg, output_reg, output_reg_counter, var, var))
                output_reg_counter += 1
            elif instr_type == "W":
                var = instr[1]
                data = instr[2]
                f.write("\tasm volatile(\"movl $%d,%%[%s_mem]\\n\" : [%s_mem] \"=m\" (%s[access_index]) : : \"memory\");\n" % (data, var, var, var))
            elif instr_type == "RMW":
                var = instr[1]
                f.write("\tasm volatile(\"lock incl %%[%s_mem]\\n\" : [%s_mem] \"=m\" (%s[access_index]) : : \"memory\");\n" % (var, var, var))
            elif instr_type == "mfence":
                f.write("\tasm volatile(\"mfence\n\" : : : \"memory\");\n")
            elif instr_type == "WPTE":
                var = instr[1]
                data = instr[2]
                f.write("\t%s = mmap(%s, ITERATIONS*CHARS_ON_CACHELINE, PROT_READ|PROT_WRITE, MAP_SHARED|MAP_FIXED, %s_fd, 0);\n" % (var, var, data))
            else:
                raise Exception("Unknown instruction type in ELT#%d." % test_number)

        # barrier
        f.write("\tpthread_barrier_wait(&barr2);\n\n")

        f.write("\treturn NULL;\n")
        f.write("}\n\n")

    # ELT process
    f.write("void ELT(int iter)\n")
    f.write("{\n")
    f.write("\tpthread_barrier_init(&barr, NULL, ELT_THREADS);\n\n")
    f.write("\tpthread_barrier_init(&barr2, NULL, ELT_THREADS);\n\n")

    # get shared variable print_counter
    f.write("\tint access_index = iter*INTS_ON_CACHELINE;\n\n")
    f.write("\toutputs = (int *) malloc(%d*sizeof(int));\n\n" % total_loads)
    f.write("\tshmid = shmget(key, sizeof(int), 0666 | IPC_CREAT);\n")
    f.write("\tprint_counter = (int *) shmat(shmid, 0, 0);\n\n")

    # initialize thread arrays
    f.write("\tpthread_t t[ELT_THREADS];\n")
    f.write("\tint thread_order[ELT_THREADS];\n")
    f.write("\tbool elt_thread_order[ELT_THREADS];\n")
    f.write("\tint elt_index = ELT_THREADS;\n\n")
    f.write("\tfor (int k = 0; k < ELT_THREADS; k++)\n")
    f.write("\t{\n")
    f.write("\t\tthread_order[k] = ELT_THREADS;\n")
    f.write("\t\telt_thread_order[k] = 0;\n")
    f.write("\t}\n\n")

    # get thread array order
    f.write("\tfor (int k = 0; k < ELT_THREADS; k++)\n")
    f.write("\t{\n")
    f.write("\t\tdo {\n")
    f.write("\t\t\telt_index = rand() % ELT_THREADS;\n")
    f.write("\t\t} while (elt_thread_order[elt_index]);\n")
    f.write("\t\tthread_order[elt_index] = k;\n")
    f.write("\t\telt_thread_order[elt_index] = 1;\n")
    f.write("\t}\n\n")

    # kick off ELT threads
    f.write("\tfor (int k = 0; k < ELT_THREADS; k++)\n")
    f.write("\t{\n")
    f.write("\t\tif (thread_order[k] == 0)\n")
    f.write("\t\t{\n")
    f.write("\t\t\tpthread_create(&t[0], NULL, T0, (void *) (intptr_t) access_index);\n")
    f.write("\t\t}\n")
    for x in xrange(1,len(threads)):
        f.write("\t\telse if (thread_order[k] == %d)\n" % x)
        f.write("\t\t{\n")
        f.write("\t\t\tpthread_create(&t[%d], NULL, T%d, (void *) (intptr_t) access_index);\n" % (x, x))
        f.write("\t\t}\n")
    f.write("\t\telse\n")
    f.write("\t\t{\n")
    f.write("\t\t\treturn;\n")
    f.write("\t\t}\n")
    f.write("\t}\n\n")

    # join threads
    f.write("\tfor (int k = 0; k < ELT_THREADS; k++)\n")
    f.write("\t{\n")
    f.write("\t\tpthread_join(t[k], NULL);\n")
    f.write("\t}\n\n")

    # wait for iter turn to print outputs
    f.write("\twhile(*print_counter != iter);\n\n")

    # print iter and outputs
    f.write("\tprintf(\"Iter %d\\n\", iter);\n")
    f.write("\tfflush(stdout);\n")
    f.write("\tprintf(\"Outputs:\");\n")
    f.write("\tfflush(stdout);\n")
    f.write("\tfor (int k = 0; k < %d; k++)\n" % total_loads)
    f.write("\t{\n")
    f.write("\t\tprintf(\" %d\", outputs[k]);\n");
    f.write("\t\tfflush(stdout);\n")
    f.write("\t}\n")
    f.write("\tprintf(\"\\n\");\n")
    f.write("\tfflush(stdout);\n\n")

    # print final data values
    f.write("\tprintf(\"Final data values: %d %d\\n\", x[access_index], y[access_index]);\n")
    f.write("\tfflush(stdout);\n\n")

    # print final PA values
    f.write("\tint a_final, b_final, c_final, d_final;\n")
    f.write("\tlseek(a_fd, access_index*4, SEEK_SET);\n")
    f.write("\tread(a_fd, &a_final, sizeof(int));\n")
    f.write("\tlseek(b_fd, access_index*4, SEEK_SET);\n")
    f.write("\tread(b_fd, &b_final, sizeof(int));\n")
    f.write("\tlseek(c_fd, access_index*4, SEEK_SET);\n")
    f.write("\tread(c_fd, &c_final, sizeof(int));\n")
    f.write("\tlseek(d_fd, access_index*4, SEEK_SET);\n")
    f.write("\tread(d_fd, &d_final, sizeof(int));\n\n")
    f.write("\tprintf(\"Final PA values: %d %d %d %d\\n\", a_final, b_final, c_final, d_final);\n")
    f.write("\tfflush(stdout);\n\n")

    # increment and detach from print_counter
    f.write("\t*print_counter += 1;\n")
    f.write("\tshmdt(print_counter);\n")
    f.write("\texit(0);\n")
    f.write("}\n\n")

    # non-testing threads random access function
    f.write("void rand_access(void *vargp)\n")
    f.write("{\n")
    f.write("\tshmid2 = shmget(kill_key, sizeof(int), 0666 | IPC_CREAT);\n")
    f.write("\tkill_sig = (int *) shmat(shmid2, 0, 0);\n")
    f.write("\tint num_pages = RAM_SIZE/2/INTS_ON_PAGE;\n\n")
    f.write("\twhile (!*kill_sig)\n")
    f.write("\t{\n")
    f.write("\t\tint ptr = rand() % num_pages;\n")
    f.write("\t\tint index = rand() % INTS_ON_PAGE;\n")
    f.write("\t\tint result = z[ptr][index];\n")
    f.write("\t}\n\n")
    f.write("\tshmdt(kill_sig);\n")
    f.write("\treturn;\n")
    f.write("}\n\n")

    # initialize extra array values
    f.write("void initialize_extra_array(int** array)\n")
    f.write("{\n")
    f.write("\tint num_pages = RAM_SIZE/2/INTS_ON_PAGE;\n")
    f.write("\tfor (int i = 0; i < num_pages; i++)\n")
    f.write("\t{\n")
    f.write("\t\tarray[i] = (int *) malloc(INTS_ON_PAGE*sizeof(int));\n")
    f.write("\t\tfor (int j = 0; j < INTS_ON_PAGE; j++)\n")
    f.write("\t\t{\n")
    f.write("\t\t\tarray[i][j] = i+%d;\n" % curr_data)
    f.write("\t\t}\n")
    f.write("\t}\n\n")
    f.write("\treturn;\n")
    f.write("}\n\n")

    # main function

    f.write("int main(int argc, char const *argv[])\n")
    f.write("{\n")
    f.write("\tshmid = shmget(key, sizeof(int), 0666 | IPC_CREAT);\n")
    f.write("\tprint_counter = (int *) shmat(shmid, 0, 0);\n")
    f.write("\t*print_counter = 0;\n\n")
    f.write("\tshmid2 = shmget(kill_key, sizeof(int), 0666 | IPC_CREAT);\n")
    f.write("\tkill_sig = (int *) shmat(shmid2, 0, 0);\n")
    f.write("\t*kill_sig = 0;\n\n")
    f.write("\tsrand(time(0));\n\n")
    f.write("\tinitialize_extra_array(z);\n\n")

    # mmap x and y to a and b, open c and d files as well
    f.write("\tconst char *a_filepath = argv[1];\n")
    f.write("\tconst char *b_filepath = argv[2];\n")
    f.write("\tconst char *c_filepath = argv[3];\n")
    f.write("\tconst char *d_filepath = argv[4];\n\n")
    f.write("\ta_fd = open(a_filepath, O_RDWR);\n")
    f.write("\tif (a_fd < 0)\n")
    f.write("\t{\n")
    f.write("\t\tprintf(\"%s failed to open.\\n\", a_filepath);\n")
    f.write("\t\tfflush(stdout);\n")
    f.write("\t\treturn 1;\n")
    f.write("\t}\n\n")
    f.write("\tb_fd = open(b_filepath, O_RDWR);\n")
    f.write("\tif (b_fd < 0)\n")
    f.write("\t{\n")
    f.write("\t\tprintf(\"%s failed to open.\\n\", b_filepath);\n")
    f.write("\t\tfflush(stdout);\n")
    f.write("\t\treturn 1;\n")
    f.write("\t}\n\n")
    f.write("\tc_fd = open(c_filepath, O_RDWR);\n")
    f.write("\tif (c_fd < 0)\n")
    f.write("\t{\n")
    f.write("\t\tprintf(\"%s failed to open.\\n\", c_filepath);\n")
    f.write("\t\tfflush(stdout);\n")
    f.write("\t\treturn 1;\n")
    f.write("\t}\n\n")
    f.write("\td_fd = open(d_filepath, O_RDWR);\n")
    f.write("\tif (d_fd < 0)\n")
    f.write("\t{\n")
    f.write("\t\tprintf(\"%s failed to open.\\n\", d_filepath);\n")
    f.write("\t\tfflush(stdout);\n")
    f.write("\t\treturn 1;\n")
    f.write("\t}\n\n")
    # f.write("\tstruct stat a_stats, b_stats, c_stats, d_stats;\n")
    # f.write("\tint err = fstat(x_fd, &x_stats);\n")
    # f.write("\tif (err < 0)\n")
    # f.write("\t{\n")
    # f.write("\t\tprintf(\"%s stats not found.\\n\", x_filepath);\n")
    # f.write("\t\tfflush(stdout);\n")
    # f.write("\t\treturn 2;\n")
    # f.write("\t}\n")
    # f.write("\terr = fstat(y_fd, &y_stats);\n")
    # f.write("\tif (err < 0)\n")
    # f.write("\t{\n")
    # f.write("\t\tprintf(\"%s stats not found.\\n\", y_filepath);\n")
    # f.write("\t\tfflush(stdout);\n")
    # f.write("\t\treturn 2;\n")
    # f.write("\t}\n\n")
    f.write("\tx = mmap(NULL, ITERATIONS*CHARS_ON_CACHELINE, PROT_READ|PROT_WRITE, MAP_SHARED, a_fd, 0);\n")
    f.write("\tif (x == MAP_FAILED)\n")
    f.write("\t{\n")
    f.write("\t\tprintf(\"%s failed mmap.\\n\", a_filepath);\n")
    f.write("\t\tfflush(stdout);\n")
    f.write("\t\treturn 3;\n")
    f.write("\t}\n\n")
    f.write("\ty = mmap(NULL, ITERATIONS*CHARS_ON_CACHELINE, PROT_READ|PROT_WRITE, MAP_SHARED, b_fd, 0);\n")
    f.write("\tif (y == MAP_FAILED)\n")
    f.write("\t{\n")
    f.write("\t\tprintf(\"%s failed mmap.\\n\", b_filepath);\n")
    f.write("\t\tfflush(stdout);\n")
    f.write("\t\treturn 3;\n")
    f.write("\t}\n\n")

    f.write("\tprintf(\"Hello from user ELT#%d.\\n\", test_number);\n")
    f.write("\tfflush(stdout);\n\n")
    # f.write("\tint stress_processes = NUM_CORES;\n")
    f.write("\tint stress_processes = 1;\n")
    f.write("\tprintf(\"Number of stress processes: %d\\n\", stress_processes);\n")
    f.write("\tfflush(stdout);\n\n")
    f.write("\tpid_t p[stress_processes];\n")
    f.write("\tint pcounter = 0;\n\n")

    # start stress processes
    f.write("\tif (stress)\n")
    f.write("\t{\n")
    f.write("\t\tfor (int k = 0; k < stress_processes; k++)\n")
    f.write("\t\t{\n")
    f.write("\t\t\tpid_t fork_retval = fork();\n")
    f.write("\t\t\tif (fork_retval == 0)\n")
    f.write("\t\t\t{\n")
    f.write("\t\t\t\trand_access(NULL);\n")
    f.write("\t\t\t\treturn 0;\n")
    f.write("\t\t\t}\n")
    f.write("\t\t\telse\n")
    f.write("\t\t\t{\n")
    f.write("\t\t\t\tp[pcounter] = fork_retval;\n")
    f.write("\t\t\t\tpcounter++;\n")
    f.write("\t\t\t}\n")
    f.write("\t\t}\n")
    f.write("\t}\n\n")

    # kick off child ELT processes
    f.write("\tint status = 0;\n")
    f.write("\tchild_counter = 0;\n")
    f.write("\tfor (int j = 0; j < ITERATIONS; j++)\n")
    f.write("\t{\n")
    f.write("\t\tpid_t elt_retval = fork();\n")
    f.write("\t\tif (elt_retval == 0)\n")
    f.write("\t\t{\n")
    f.write("\t\t\tELT(child_counter);\n")
    f.write("\t\t\treturn 0;\n")
    f.write("\t\t}\n")
    f.write("\t\telse\n")
    f.write("\t\t{\n")
    f.write("\t\t\tchild_counter += 1;\n")
    f.write("\t\t}\n")
    f.write("\t\tif (child_counter > 2)\n")
    f.write("\t\t{\n")
    f.write("\t\t\twait(&status);\n")
    f.write("\t\t}\n")
    f.write("\t}\n\n")

    # wait for all ELT iters to finish printing results
    f.write("\twhile(*print_counter != child_counter);\n\n")

    # kill stress processes
    f.write("\tif (stress)\n")
    f.write("\t{\n")
    f.write("\t\t*kill_sig = 1;\n")
    f.write("\t}\n\n")
    
    # end program
    f.write("\tprintf(\"Completed user ELT#%d.\\n\", test_number);\n")
    f.write("\tfflush(stdout);\n\n")
    f.write("\tshmdt(print_counter);\n\n")
    f.write("\tmunmap(x, ITERATIONS*CHARS_ON_CACHELINE);\n")
    f.write("\tmunmap(y, ITERATIONS*CHARS_ON_CACHELINE);\n\n")
    f.write("\tclose(a_fd);\n")
    f.write("\tclose(b_fd);\n")
    f.write("\tclose(c_fd);\n")
    f.write("\tclose(d_fd);\n\n")
    # to try without freeing, comment out lines from here ***
    f.write("\tfor (int i = 0; i < sizeof(z)/sizeof(int*); i++)\n")
    f.write("\t{\n")
    f.write("\t\tfree(z[i]);\n")
    f.write("\t}\n\n")
    # *** to here
    f.write("\treturn 0;\n")
    f.write("}\n")

    f.close()


def main(argv):

    global outdir
    global curr_data

    tests = []
    all_tests = []
    infile = ""
    indir = False
    outfile = ""
    pte_write_patterns = [["b", "a"], ["b", "c"], ["c", "a"], ["c", "c"], ["c", "d"]]

    # Collect all tests from TransForm outputs.

    usage_string = "\nusage: \t sys_2VA_x86t_elt_program_generator.py [arguments] \
                 \n\nDescription: \tGenerate ELT programs from TransForm output files. \
                 \n\t*ONLY FOR SYSTEM-LEVEL ELTS WITH 1 VA ACCESS.* \
                 \n\nArguments: \
                 \n\t-h or --help \t\t\t\t Display this help and exit \
                 \n\t-i or --input <Alloy_outfile> \t\t File containing TransForm output \
                 \n\t-d or --directory \t\t Indicates input is a directory \
                 \n\t-o or --output \t\t Output directory for generated ELTs \
                 \n\t-x or --index \t\t Output file for index of ELTs";

    try:
        opts, args = getopt.getopt(argv,"hi:do:x:",["help","input","directory","output","index"]);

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
        elif opt in ("-o", "--output"):
            outdir = arg
        elif opt in ("-x", "--index"):
            outfile = arg

    if not (os.path.isfile(os.path.expanduser(infile)) or os.path.isdir(os.path.expanduser(infile))):
        print "ERROR: select a valid TransForm input file"
        print usage_string;
        sys.exit(1)

    if not os.path.isdir(os.path.expanduser(outdir)):
        print "ERROR: invalid outcome output directory"
        print usage_string;
        sys.exit(1)
    
    if indir:
        for suite in os.listdir(infile):
            with open(infile + "/" + suite, 'r') as file_object:
                line = file_object.readline()
                while line:
                    if "New hash" in line:
                        test_hash = re.search("New\shash\s\([0-9]+/[0-9]+\)\s[0-9]+-[0-9]+-[0-9]+\s[0-9]+:[0-9]+:[0-9]+\.?[0-9]+?:\s(.*)$", line)
                        if test_hash:
                            test = test_hash.group(1)
                            all_tests.append(test)
                    line = file_object.readline()
                file_object.close()

    else:
        with open(infile, 'r') as file_object:
            line = file_object.readline()
            while line:
                if "New hash" in line:
                    test_hash = re.search("New\shash\s\([0-9]+/[0-9]+\)\s[0-9]+-[0-9]+-[0-9]+\s[0-9]+:[0-9]+:[0-9]+\.?[0-9]+?:\s(.*)$", line)
                    if test_hash:
                        test = test_hash.group(1)
                        all_tests.append(test)
                line = file_object.readline()
            file_object.close()
    
    all_tests = list(dict.fromkeys(all_tests))

    # Remove non-system tests and create test index file.

    test_number = 0
    f = open(outfile, "w")
    for test in all_tests:
        if ((("WPTE" in test) or ("I" in test)) and "a2" in test):
            f.write("%d: %s\n" % (test_number, test))
            test_number += 1
            tests.append(test)
    f.close()

    if not (os.path.exists("./" + outdir)):
        os.mkdir("./" + outdir)

    for test_number, test in enumerate(tests):
        for pattern in pte_write_patterns:
            threads = []
            thread_counter = 0
            addr_dict = {}
            var_counter = 0
            test_desc = test.split("_")
            skip_write = False
            curr_data = 5
            data_inc = 1
            if ("Rm" in test):
                data_inc = 2
            for x in xrange(0,len(test_desc)):
                if test_desc[x] == "T":
                    threads.append([])
                    for y in xrange(x + 1,len(test_desc)):
                        memop_var = ""
                        if test_desc[y] == "T":
                            thread_counter += 1
                            break
                        elif "Ra" in test_desc[y]:
                            addr = test_desc[y][1:]
                            if not (addr in addr_dict):
                                if var_counter == 0:
                                    addr_dict[addr] = "x"
                                    var_counter += 1
                                elif var_counter == 1:
                                    addr_dict[addr] = "y"
                                else:
                                    raise Exception("More than 2 variables required for ELT#%d." % test_number)
                            memop_var = addr_dict[addr]
                            threads[thread_counter].append(["R", memop_var])
                        elif "Wa" in test_desc[y]:
                            if skip_write:
                                skip_write = False
                                continue
                            addr = test_desc[y][1:]
                            if not (addr in addr_dict):
                                if var_counter == 0:
                                    addr_dict[addr] = "x"
                                    var_counter += 1
                                elif var_counter == 1:
                                    addr_dict[addr] = "y"
                                else:
                                    raise Exception("More than 2 variables required for ELT#%d." % test_number)
                            memop_var = addr_dict[addr]
                            threads[thread_counter].append(["W", memop_var, curr_data])
                            curr_data += data_inc
                        elif "Rm" in test_desc[y]:
                            addr = test_desc[y][2:]
                            if not (addr in addr_dict):
                                if var_counter == 0:
                                    addr_dict[addr] = "x"
                                    var_counter += 1
                                elif var_counter == 1:
                                    addr_dict[addr] = "y"
                                else:
                                    raise Exception("More than 2 variables required for ELT#%d." % test_number)
                            memop_var = addr_dict[addr]
                            threads[thread_counter].append(["RMW", memop_var])
                            skip_write = True
                        elif "F" in test_desc[y]:
                            threads[thread_counter].append(["mfence"])
                        elif "WPTE" in test_desc[y]:
                            addr = test_desc[y + 1][1:]
                            if not (addr in addr_dict):
                                if var_counter == 0:
                                    addr_dict[addr] = "x"
                                    var_counter += 1
                                elif var_counter == 1:
                                    addr_dict[addr] = "y"
                                else:
                                    raise Exception("More than 2 variables required for ELT#%d." % test_number)
                            memop_var = addr_dict[addr]
                            pte_write_pa = ""
                            if memop_var == "x":
                                pte_write_pa = pattern[0]
                            elif memop_var == "y":
                                pte_write_pa = pattern[1]
                            else:
                                raise Exception("More than 2 physical address changes required for ELT#%d." % test_number)
                            threads[thread_counter].append(["WPTE", memop_var, pte_write_pa])
            generate_ELT_program(test_number, threads, pattern)

if __name__ == "__main__":
   main(sys.argv[1:])