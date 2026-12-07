# main.py - CPSC 323 Assignment 3: Symbol Table + Assembly Code Generation for Simplified Rat26F
# Simplified Rat26F: no function definitions, no "real" type
import sys
from lexer import lexer

source = ""                             # whole input file
pos = 0                                 # where the lexer reads next
token_type = ""                         # current token type
lexeme = ""                             # current lexeme
line = 1                                # current line number
prev_lexeme = ""                        # last token read (for error messages)
prev_line = 1                           # line of the last token
out = None                              # output file

symbol_table = []                       # each entry: [lexeme, memory address, type]
memory_address = 10000                  # next free memory address

MAX_INSTR = 1000                        # instruction table holds at least 1000 instructions
instr_table = []                        # each entry: [address, op, operand]
instr_address = 1                       # address of the next instruction (starts at 1)
jump_stack = []                         # addresses of JUMPZ waiting for back patching
return_jumps = []                       # addresses of JUMPs made by "return;" (patched at the end)


# ============================================================
# Error handling
# ============================================================

# Write an error message to the output file and stop
def error(msg):
    msg = "Error at line " + str(line) + ": " + msg
    out.write(msg + "\n")
    out.close()
    print(msg)
    sys.exit(1)


# Syntax error: the current token is not what the grammar expects
def error(expected):
    if token_type == "Unclosed Comment":
        stop("Lexical error at line " + str(line) + ": comment starts with '!' but is never closed")
    elif token_type == "Unknown":
        stop("Lexical error at line " + str(line) + ": invalid token '" + lexeme + "'")
    elif token_type == "EOF" and prev_lexeme == "":
        stop("Syntax error: the file is empty, expected " + expected)
    elif token_type == "EOF":
        stop("Syntax error: file ended too early, expected " + expected + " after '" + prev_lexeme + "' (line " + str(prev_line) + ")")
    else:
        stop("Syntax error at line " + str(line) + ": expected " + expected + " after '" + prev_lexeme
             + "' (line " + str(prev_line) + ") but found " + token_type + " '" + lexeme + "'")


# Semantic error: undeclared / redeclared identifier or type mismatch
def semantic_error(msg, at_line):
    stop("Semantic error at line " + str(at_line) + ": " + msg)


# ============================================================
# Token helpers
# ============================================================

# Get the next token (skip comments)
def next_token():
    global pos, token_type, lexeme, line, prev_lexeme, prev_line
    prev_lexeme = lexeme
    prev_line = line
    tok, pos = lexer(source, pos)
    while tok is not None and tok.token == "Comment":
        tok, pos = lexer(source, pos)
    if tok is None:
        token_type = "EOF"
        lexeme = "EOF"
        return
    token_type = tok.token
    lexeme = tok.lexeme
    line = tok.line


# True if current token is this type (Identifier...) or this lexeme (if, ;, +...)
def is_(x):
    return token_type == x or lexeme.lower() == x


# Check the current token, then move to the next one
def match(x):
    if is_(x):
        next_token()
    elif x == "Identifier":
        error("an Identifier")
    else:
        error("'" + x + "'")


# True if current token can start a statement
def is_statement():
    return is_("Identifier") or is_("{") or is_("if") or is_("return") or is_("put") or is_("get") or is_("while")


# ============================================================
# Part 1: Symbol table
# ============================================================

# Return the index of an identifier in the table, or -1 if it is not there
def lookup(name):
    for i in range(len(symbol_table)):
        if symbol_table[i][0].lower() == name.lower():
            return i
    return -1


# Insert a new identifier (error if it is already declared)
def insert(name, id_type, at_line):
    global memory_address
    if lookup(name) != -1:
        semantic_error("identifier '" + name + "' is already declared", at_line)
    symbol_table.append([name, memory_address, id_type])
    memory_address = memory_address + 1


# Return the memory address of an identifier (error if it is not declared)
def get_address(name, at_line):
    i = lookup(name)
    if i == -1:
        semantic_error("identifier '" + name + "' is used but not declared", at_line)
    return symbol_table[i][1]


# Return the type of an identifier (error if it is not declared)
def get_type(name, at_line):
    i = lookup(name)
    if i == -1:
        semantic_error("identifier '" + name + "' is used but not declared", at_line)
    return symbol_table[i][2]


# Print all identifiers in the table
def print_symbol_table():
    out.write("\nSymbol Table\n\n")
    out.write("Identifier".ljust(15) + "MemoryLocation".ljust(17) + "Type\n")
    for entry in symbol_table:
        out.write(entry[0].ljust(15) + str(entry[1]).ljust(17) + entry[2] + "\n")


# ============================================================
# Part 2: Instruction table
# ============================================================

# Add one instruction to the table
def gen_instr(op, oprnd):
    global instr_address
    if instr_address > MAX_INSTR:
        stop("Error: program needs more than " + str(MAX_INSTR) + " instructions")
    instr_table.append([instr_address, op, oprnd])
    instr_address = instr_address + 1


# Fill in the jump target of the last JUMPZ waiting on the jump stack
def back_patch(jump_addr):
    addr = jump_stack.pop()
    instr_table[addr - 1][2] = jump_addr


# Print all instructions in the table (skip empty operands)
def print_instr_table():
    out.write("Assembly Code Listing\n\n")
    for instr in instr_table:
        if instr[2] is None:
            out.write(str(instr[0]).ljust(5) + instr[1] + "\n")
        else:
            out.write(str(instr[0]).ljust(5) + instr[1].ljust(7) + str(instr[2]) + "\n")


# ============================================================
# Parser with semantic actions
# ============================================================

# <Rat26F> -> @ <Opt Declaration List> @ <Statement List>
def rat26f():
    if is_("function"):
        semantic_error("function definitions are not allowed in simplified Rat26F", line)
    match("@")
    declaration_list()
    match("@")
    statement_list()
    if token_type != "EOF":
        error("end of file")
    if len(return_jumps) > 0:
        for addr in return_jumps:
            instr_table[addr - 1][2] = instr_address
        gen_instr("LABEL", None)


# <Opt Declaration List>: zero or more "<Qualifier> <IDs> ;"
def declaration_list():
    while is_("integer") or is_("boolean") or is_("real"):
        if is_("real"):
            semantic_error("type 'real' is not allowed in simplified Rat26F", line)
        id_type = lexeme.lower()
        next_token()
        declare_id(id_type)
        while is_(","):
            match(",")
            declare_id(id_type)
        match(";")


# Put one declared identifier into the symbol table
def declare_id(id_type):
    if not is_("Identifier"):
        error("an Identifier")
    insert(lexeme, id_type, line)
    next_token()


# <Statement List> -> <Statement> <Statement List Prime>
def statement_list():
    statement()
    while is_statement():
        statement()


# <Statement> -> <Compound> | <Assign> | <If> | <Return> | <Print> | <Scan> | <While>
def statement():
    if is_("{"):
        compound()
    elif is_("Identifier"):
        assign()
    elif is_("if"):
        if_statement()
    elif is_("return"):
        return_statement()
    elif is_("put"):
        put_statement()
    elif is_("get"):
        get_statement()
    elif is_("while"):
        while_statement()
    else:
        error("a statement")


# <Compound> -> { <Statement List> }
def compound():
    match("{")
    statement_list()
    match("}")


# <Assign> -> <Identifier> = <Expression> ;   then POPM address
def assign():
    save = lexeme
    save_line = line
    address = get_address(save, save_line)
    match("Identifier")
    match("=")
    expr_type = expression()
    if expr_type != get_type(save, save_line):
        semantic_error("cannot assign " + expr_type + " to " + get_type(save, save_line) + " variable '" + save + "'", save_line)
    gen_instr("POPM", address)
    match(";")


# <If> -> if ( <Condition> ) <Statement> fi | if ( <Condition> ) <Statement> else <Statement> fi
def if_statement():
    match("if")
    match("(")
    condition()
    match(")")
    statement()
    if is_("else"):
        jump_addr = instr_address
        gen_instr("JUMP", None)
        back_patch(instr_address)
        gen_instr("LABEL", None)
        match("else")
        statement()
        instr_table[jump_addr - 1][2] = instr_address
        gen_instr("LABEL", None)
    else:
        back_patch(instr_address)
        gen_instr("LABEL", None)
    match("fi")


# <Return> -> return ;   jumps to the end of the program (no functions, so no return value)
def return_statement():
    match("return")
    if not is_(";"):
        semantic_error("return with a value is not allowed (no functions in simplified Rat26F)", line)
    return_jumps.append(instr_address)
    gen_instr("JUMP", None)
    match(";")


# <Print> -> put ( <Expression> ) ;   then STDOUT
def put_statement():
    match("put")
    match("(")
    expression()
    gen_instr("STDOUT", None)
    match(")")
    match(";")


# <Scan> -> get ( <IDs> ) ;   STDIN and POPM for each identifier
def get_statement():
    match("get")
    match("(")
    read_id()
    while is_(","):
        match(",")
        read_id()
    match(")")
    match(";")


# Read one value from input and store it in an identifier: STDIN, POPM
def read_id():
    if not is_("Identifier"):
        error("an Identifier")
    gen_instr("STDIN", None)
    gen_instr("POPM", get_address(lexeme, line))
    next_token()


# <While> -> while ( <Condition> ) <Statement>   with LABEL, JUMP back, back patch JUMPZ
def while_statement():
    addr = instr_address
    gen_instr("LABEL", None)
    match("while")
    match("(")
    condition()
    match(")")
    statement()
    gen_instr("JUMP", addr)
    back_patch(instr_address)


# <Condition> -> <Expression> <Relop> <Expression>   then compare and JUMPZ
def condition():
    left_type = expression()
    op = lexeme
    op_line = line
    if op not in ["==", "!=", ">", "<", "<=", ">="]:
        error("a relational operator")
    next_token()
    right_type = expression()

    if left_type != right_type:
        semantic_error("cannot compare " + left_type + " with " + right_type, op_line)
    if left_type == "boolean" and op not in ["==", "!="]:
        semantic_error("booleans can only be compared with == or !=", op_line)

    if op == "<":
        gen_instr("LES", None)
    elif op == ">":
        gen_instr("GRT", None)
    elif op == "==":
        gen_instr("EQU", None)
    elif op == "!=":
        gen_instr("NEQ", None)
    elif op == ">=":
        gen_instr("GEQ", None)
    else:
        gen_instr("LEQ", None)
    jump_stack.append(instr_address)
    gen_instr("JUMPZ", None)


# Check that both sides of + - * / are integers
def check_arithmetic(left_type, right_type, op, op_line):
    if left_type != "integer" or right_type != "integer":
        semantic_error("arithmetic '" + op + "' is only allowed on integers (found " + left_type + " and " + right_type + ")", op_line)


# <Expression> -> <Term> <Expression Prime>   returns the type
def expression():
    left_type = term()
    while is_("+") or is_("-"):
        op = lexeme
        op_line = line
        next_token()
        right_type = term()
        check_arithmetic(left_type, right_type, op, op_line)
        if op == "+":
            gen_instr("ADD", None)
        else:
            gen_instr("SUB", None)
    return left_type


# <Term> -> <Factor> <Term Prime>   returns the type
def term():
    left_type = factor()
    while is_("*") or is_("/"):
        op = lexeme
        op_line = line
        next_token()
        right_type = factor()
        check_arithmetic(left_type, right_type, op, op_line)
        if op == "*":
            gen_instr("MUL", None)
        else:
            gen_instr("DIV", None)
    return left_type


# <Factor> -> - <Primary> | <Primary>   (-x is done as 0 - x)   returns the type
def factor():
    if is_("-"):
        minus_line = line
        next_token()
        gen_instr("PUSHI", 0)
        primary_type = primary()
        if primary_type != "integer":
            semantic_error("unary '-' is only allowed on integers (found " + primary_type + ")", minus_line)
        gen_instr("SUB", None)
        return "integer"
    return primary()


# <Primary> -> <Identifier> | <Integer> | ( <Expression> ) | true | false   returns the type
def primary():
    if is_("Identifier"):
        name = lexeme
        name_line = line
        gen_instr("PUSHM", get_address(name, name_line))
        next_token()
        if is_("("):
            semantic_error("function call '" + name + "(...)' is not allowed in simplified Rat26F", name_line)
        return get_type(name, name_line)
    elif is_("Integer"):
        gen_instr("PUSHI", int(lexeme))
        next_token()
        return "integer"
    elif is_("true"):
        gen_instr("PUSHI", 1)
        next_token()
        return "boolean"
    elif is_("false"):
        gen_instr("PUSHI", 0)
        next_token()
        return "boolean"
    elif is_("Real"):
        semantic_error("real number '" + lexeme + "' is not allowed in simplified Rat26F", line)
    elif is_("("):
        match("(")
        expr_type = expression()
        match(")")
        return expr_type
    else:
        error("an Identifier, Integer, true, false or '('")


# Read the file, parse it, print the assembly code and the symbol table
def main():
    global source, out
    if len(sys.argv) < 2 or sys.argv[1][-4:] != ".txt":
        print("Usage: python main.py <filename.txt>")
        return
    try:
        source = open(sys.argv[1]).read()
    except FileNotFoundError:
        print("File not found: " + sys.argv[1])
        return

    out_name = sys.argv[1][:-4] + "_output.txt"
    out = open(out_name, "w")
    next_token()
    rat26f()
    print_instr_table()
    print_symbol_table()
    out.close()
    print("No errors. Output written to " + out_name)


main()
