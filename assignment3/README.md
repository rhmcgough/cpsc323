# Project 3 (Symbol Table and Assembly Code Generation)
This is our implementation of a symbol table and assembly code generator for the simplified Rat26F language, for CPSC 323 Project 3 at CSUF, in fall 2026.

Simplified Rat26F has no function definitions and no `real` type. `true` is stored as 1 and `false` as 0.

## Getting Started
### Dependencies:
* Requires python 3
* Project was built to be platform independent. Should work on most Operating Systems (Windows, MacOS, Most Linux distros).

## Usage
```
python3 main.py <filename.txt>
```

## Using the Program:
1. If you're viewing this on github, clone this repository!
2. Navigate to the cloned repository's directory. For this phase in the project's development, navigate to `cpsc323/assignment3`
3. Add any files you would like to process into the directory.
4. Start the program using `python main.py <your_file.txt>`. Note that the program will reject any file that does not end in .txt.
5. The program will produce a file in the same directory, adding `_output.txt` to the end of your file's name. It holds the numbered assembly code listing followed by the symbol table, or an error message with its line number.

## What the Program Does
* Symbol table: every declared identifier is stored with its memory address (starting at 10000) and type. Using an undeclared identifier, declaring one twice, or mixing types results in an error.
* Type checking: arithmetic (`+ - * /`, unary `-`) is only allowed on integers. Both sides of an assignment or comparison must have the same type. Booleans can only be compared with `==` and `!=`.
* Code generation: instructions are stored in a table (up to 1000, numbered from 1) and printed at the end. `if` and `while` use `JUMPZ` with back patching through a jump stack. Only the 18 instructions given in the assignment are used.

## Test Files
* `test_small.txt` (6 lines), `test_boolean.txt` (15 lines), `test_if_while.txt` (20 lines), `test_big.txt` (31 lines): valid programs
* `prof_sample.txt`: the sample program from the assignment
* `test_type_error.txt`: a program with a type error, to show the error message
* Each `*_output.txt` file is the result of running `main.py` on the test file with the same name

## Contributors
* Ryan McGough
* Hoang Nguyen
* Alejandro Rojas
