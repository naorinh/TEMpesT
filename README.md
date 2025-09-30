# TEMpesT
An empirical full-system memory transistency model (MTM) testing framework

**This repo is currently being updated.**

## Content Overview

This repo contains the following resources to help you get started with TEMpesT and run enhanced litmus tests (ELTs) on your own system.
- Sample programs: All the ELTs used for validating x86t_elt in the TEMpesT paper are provided in:
  - `ghost_x86t_elt_programs_10k/`
  - `sys_1VA_x86t_elt_programs_10k/`
  - `sys_2VA_multiva_x86t_elt_programs_10k/`
- ELT code generation + run scripts:
  - `ghost_x86t_elt_program_generator.py`
  - `sys_1VA_x86t_elt_program_generator.py`
  - `sys_2VA_x86t_elt_program_generator.py`
  - `run_ELTs.py`
- Additional helper scripts and files:
  - `memacc_files/` -- data files for memory accesses
  - `pa_file_compare.py` -- compare values at each physical address in the memory files
  - `outcome_counter.py` -- count number of observed outcomes for each ELT
  - `outcome_cumulative_counter.py` -- count total number of observed outcomes across all ELTs
  - `outcome_count_compare.py` -- compare number of observed outcomes between two result files
  - `elt_permitted_outcome_comparison.py` -- check if all observed outcomes for an ELT are permitted
  - `elt_outcome_extraction.py` -- get list of possible permitted outcomes (according to x86t_elt) for a given ELT
  - `identical_ELT_code_finder.py` -- find duplicate ELT programs
- ELT lists:
  - `all_tests.txt`
  - `ghost_x86t_elt_index.txt`
  - `sys_1VA_x86t_elt_index.txt`
  - `sys_2VA_x86t_elt_index.txt`

## Generating ELT programs



## Running ELT programs and collecting results
