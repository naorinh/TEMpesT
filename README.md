# TEMpesT: Testing Empirically for Memory Transistency
An empirical full-system memory transistency model (MTM) testing framework

## Content Overview

This repo contains the following resources to help you get started with TEMpesT and run enhanced litmus tests (ELTs) on your own system.
- Sample programs -- All the ELTs used for validating x86t_elt in the TEMpesT paper and their permitted outcomes are provided in:
  - `ghost_x86t_elt_programs_10k/`
  - `sys_1VA_x86t_elt_programs_10k/`
  - `sys_2VA_x86t_elt_programs_10k/`
  - `ghost_x86t_elt_permitted_outcomes/`
  - `sys_x86t_elt_permitted_outcomes/`
- ELT code generation + run scripts:
  - `ghost_x86t_elt_program_generator.py`
  - `sys_1VA_x86t_elt_program_generator.py`
  - `sys_2VA_x86t_elt_program_generator.py`
  - `run_ELTs.py`
- Additional helper scripts and files:
  - `memacc_files/` -- data files for memory accesses
  - `outcome_counter.py` -- count the number of times each outcome was observed for each ELT
  - `elt_permitted_outcome_checker.py` -- check if all observed outcomes for an ELT are permitted
  - `identical_ELT_code_finder.py` -- find duplicate ELT programs
  - `tempest.pdf` -- TEMpesT ACM TACO paper *(COMING SOON)*
- ELT lists:
  - `all_tests.txt`
  - `ghost_x86t_elt_index.txt`
  - `sys_1VA_x86t_elt_index.txt`
  - `sys_2VA_x86t_elt_index.txt`

## Requirements

You will need Python 3. We have tested on versions >= 3.6, but older versions may work as well.

## Generating ELT programs

Three scripts are provided for generating each of the subsets of ${\tt x86t\_elt}$ ELT programs presented in the TransForm paper: *Ghost*, *System_1VA*, and *System_2VA*. They can be used to translate ELT descriptions outputted by [TransForm](https://github.com/naorinh/transform) into C programs that can be run on a system to test MTM compliance.

To generate ELT programs targeting a specific machine, replace the values for `RAM_SIZE` and `NUM_CORES` on lines 42 and 43 in each program generator script with values specific to the target machine.

Usage:
```
python3 [ghost/sys_1VA/sys_2VA]_x86t_elt_program_generator.py -i <TransForm_output_file/directory> [-d] -o <program_output_directory> -x <outputed_ELT_index_list_file>
```
- `-i <TransForm_output_file/directory>` -- Provide the input file(s) path with TransForm-generated program descriptions that will be translated to executable ELT programs.
- `-d` -- This flag indicates whether the input from TransForm is a directory with multiple input files. Leaving this flag out will assume a single file is specified.
- `-o <program_output_directory>` -- Provide the directory path to contain all generated ELT C programs.
- `-x <outputed_ELT_index_list_file>` -- The outputed ELT programs are numbered. Specify a filename here to store an index mapping the generated ELT numbers to the particular ELT descriptions they represent.

Note that index files for the samnple program directories in this repo are also provided (`*_x86t_elt_index.txt` files).

To ensure duplicate ELT programs are not tested (as some TransForm-generated ELT descriptions can lead to identical programs -- see Section 4.1 in the TEMpesT ACM TACO paper), you may find duplicates and remove them:
```
python3 identical_ELT_code_finder.py <ELT_program_directory> [<unique_ELT_program_directory>]
```
- `<ELT_program_directory>` -- Provide the directory path containing all generated ELT C programs.
- `<unique_ELT_program_directory>` -- Optionally, provide a separate directory path for copying only unique ELT programs into.

Note that the directories of sample programs in this repo contain duplicate ELT programs as they are the full directory of programs generated from TransForm outputs.

## Running ELT programs and analyzing results

To run a set of ELTs and collect their outcomes:
```
python3 run_ELTs.py -i <input_ELTs_directory> -o <ELT_outcome_directory>
```
- `-i <input_ELTs_directory>` -- Provide the directory path containing the ELTs you wish to run.
- `-o <ELT_outcome_directory>` -- Provide the directory path for storing the outcomes observed from each ELT.

Once the ELTs have completed, you may analyze the ELT outcomes using several provided scripts.

To count the number of times each unique outcome was observed for each ELT:
```
python3 outcome_counter.py <ELT_outcome_directory> <count_directory>
```
- `<ELT_outcome_directory>` -- Provide the directory path where observed ELT outcomes have been stored.
- `<count_directory>` -- Provide the directory path where the outcome count files for each ELT should be stored.

To find any forbidden outcomes for each ELT:
```
python3 elt_permitted_outcome_checker.py -i <ELT_outcomes> [-d] -p <permitted_outcome_directory> -x <ELT_index_file>
```
- `-i <ELT_outcomes>` -- Provide the file or directory path where observed ELT outcomes have been stored.
- `-d` -- This flag indicates whether the provided path for observed ELT outcomes is a directory. Leaving this flag out will assume a single file is specified.
- `-p <permitted_outcome_directory>` -- Provide the path for the directory containing the ELT outcomes considered permitted for the ELTs of interest.
- `-x <ELT_index_file>` -- Provide the filename for the generated index of ELT numbers mapped to their descriptions.

## Questions?

You may reach out to Naorin Hossain with any questions: naorin.hossain@ibm.com.
