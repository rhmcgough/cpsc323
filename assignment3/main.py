# main.py - CPSC 323 Assignment 3: Symbol Table + Assembly Code Generation for Simplified Rat26F
# Simplified Rat26F: no function definitions, no "real" type
# Hoang Nguyen

import sys
from lexer import lexer

source = ""                             # whole input file
pos = 0                                 # where the lexer reads next
token_type = ""                         # current token type
lexeme = ""                             # current lexeme
line = 1                                # current line number
out = None                              # output file

symbol_table = []                       # each entry: [lexeme, memory address, type]
memory_address = 10000                  # next free memory address

instr_table = []         # each entry is [address, op, operand]
instr_address = 1        # address of the next instruction
jump_stack = []          # JUMPZ addresses waiting for back patch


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


# ============================================================
# Token helpers
# ============================================================

# Get the next token (skip comments)
def next_token():
    global pos, token_type, lexeme, line
    tok, pos = lexer(source, pos)
    while tok is not None and tok.token == "Comment":
        tok, pos = lexer(source, pos)
    if tok is None:
        token_type = "EOF"
        lexeme = "EOF"
    else:
        token_type = tok.token
        lexeme = tok.lexeme
        line = tok.line
        if token_type == "Unknown":
            error("invalid token '" + lexeme + "'")
        if token_type == "Unclosed Comment":
            error("comment is never closed with '!'")


# True if current token is this type (Identifier...) or this lexeme (if, ;, +...)
def is_(x):
    return token_type == x or lexeme.lower() == x


# Check the current token is x, then read the next token
def match(x):
    if is_(x):
        next_token()
    else:
        error("expected " + x + " but found '" + lexeme + "'")

# ============================================================
# Part 1: Symbol table
# ============================================================

# Return the index of an identifier in the table, or -1 if it is not there
def lookup(name):
    for i in range(len(symbol_table)):
        if symbol_table[i][0].lower() == name.lower():
            return i
    return -1


# Add a new identifier to the table
def insert(name, id_type):
    global memory_address
    if lookup(name) != -1:
        error("identifier '" + name + "' is already declared")
    symbol_table.append([name, memory_address, id_type])
    memory_address = memory_address + 1


# Return the memory address of an identifier
def get_address(name):
    i = lookup(name)
    if i == -1:
        error("identifier '" + name + "' is not declared")
    return symbol_table[i][1]


# Return the type of an identifier
def get_type(name):
    i = lookup(name)
    if i == -1:
        error("identifier '" + name + "' is not declared")
    return symbol_table[i][2]

# Print every identifier in the table
def print_symbol_table():
    out.write("\nSymbol Table\n\n")
    width = max([len("Identifier")] + [len(entry[0]) for entry in symbol_table]) + 2
    out.write("Identifier".ljust(width) + "MemoryLocation  Type\n")
    for entry in symbol_table:
        out.write(entry[0].ljust(width) + str(entry[1]).ljust(16) + entry[2] + "\n")


# ============================================================
# Part 2: Instruction table
# ============================================================

# Add one instruction to the table
def gen_instr(op, oprnd):
    global instr_address
    if instr_address > 1000:
        error("more than 1000 instructions")
    instr_table.append([instr_address, op, oprnd])
    instr_address = instr_address + 1

# Give the last waiting JUMPZ its jump address
def back_patch(jump_addr):
    addr = jump_stack.pop()
    instr_table[addr - 1][2] = jump_addr

# Print every instruction in the table
def print_instr_table():
    out.write("Assembly Code Listing\n\n")
    for instr in instr_table:
        if instr[2] == "":
            out.write(str(instr[0]) + "\t" + instr[1] + "\n")
        else:
            out.write(str(instr[0]) + "\t" + instr[1] + "\t" + str(instr[2]) + "\n")


# ============================================================
# Parser with semantic actions
# ============================================================

# <Rat26F> -> @ <Opt Declaration List> @ <Statement List>
def rat26f():
    if is_("function"):
        error("functions are not allowed")
    match("@")
    declaration_list()
    match("@")
    statement_list()
    if token_type != "EOF":
        error("expected end of file but found '" + lexeme + "'")


# <Declaration List>: zero or more "integer a, b;" or "boolean c;"
def declaration_list():
    while is_("integer") or is_("boolean") or is_("real"):
        if is_("real"):
            error("type real is not allowed")
        id_type = lexeme.lower()
        next_token()
        declare_id(id_type)
        while is_(","):
            next_token()
            declare_id(id_type)
        match(";")


# Put one identifier from a declaration into the symbol table
def declare_id(id_type):
    if not is_("Identifier"):
        error("expected Identifier but found '" + lexeme + "'")
    insert(lexeme, id_type)
    next_token()


# <Statement List>: one or more statements
def statement_list():
    statement()
    while is_("Identifier") or is_("{") or is_("if") or is_("put") or is_("get") or is_("while") or is_("return"):
        statement()



# <Statement>: pick the statement by its first token
def statement():
    if is_("{"):
        next_token()
        statement_list()
        match("}")
    elif is_("Identifier"):
        assign()
    elif is_("if"):
        if_statement()
    elif is_("put"):
        put_statement()
    elif is_("get"):
        get_statement()
    elif is_("while"):
        while_statement()
    elif is_("return"):
        error("return is not allowed (no functions)")
    else:
        error("expected a statement but found '" + lexeme + "'")

# <Assign> -> id = <Expression> ;
def assign():
    name = lexeme
    address = get_address(name)
    next_token()
    match("=")
    expr_type = expression()
    if expr_type != get_type(name):
        error("cannot assign " + expr_type + " to " + get_type(name) + " '" + name + "'")
    gen_instr("POPM", address)
    match(";")

# <If> -> if ( <Condition> ) <Statement> fi   or   ... else <Statement> fi
def if_statement():
    next_token()
    match("(")
    condition()
    match(")")
    statement()
    if is_("else"):
        jump_addr = instr_address          # JUMP over the else part
        gen_instr("JUMP", "")
        back_patch(instr_address)          # false condition goes to the else part
        gen_instr("LABEL", "")
        next_token()
        statement()
        instr_table[jump_addr - 1][2] = instr_address
        gen_instr("LABEL", "")
    else:
        back_patch(instr_address)          # false condition skips the statement
        gen_instr("LABEL", "")
    match("fi")

# <Print> -> put ( <Expression> ) ;
def put_statement():
    next_token()
    match("(")
    expression()
    gen_instr("STDOUT", "")
    match(")")
    match(";")

# <Scan> -> get ( id, id, ... ) ;
def get_statement():
    next_token()
    match("(")
    read_id()
    while is_(","):
        next_token()
        read_id()
    match(")")
    match(";")

# <While> -> while ( <Condition> ) <Statement>
def while_statement():
    start = instr_address                  # loop starts here
    gen_instr("LABEL", "")
    next_token()
    match("(")
    condition()
    match(")")
    statement()
    gen_instr("JUMP", start)               # go back to the condition
    back_patch(instr_address)              # false condition leaves the loop


# Read one input value into an identifier
def read_id():
    if not is_("Identifier"):
        error("expected Identifier but found '" + lexeme + "'")
    gen_instr("STDIN", "")
    gen_instr("POPM", get_address(lexeme))
    next_token()

# <Condition> -> <Expression> <Relop> <Expression>
def condition():
    left = expression()
    op = lexeme
    if op != "<" and op != ">" and op != "==" and op != "!=" and op != "<=" and op != ">=":
        error("expected a relational operator but found '" + lexeme + "'")
    next_token()
    right = expression()

    if left != right:
        error("cannot compare " + left + " with " + right)
    if left == "boolean" and op != "==" and op != "!=":
        error("booleans can only use == or !=")

    if op == "<":
        gen_instr("LES", "")
    elif op == ">":
        gen_instr("GRT", "")
    elif op == "==":
        gen_instr("EQU", "")
    elif op == "!=":
        gen_instr("NEQ", "")
    elif op == ">=":
        gen_instr("GEQ", "")
    else:
        gen_instr("LEQ", "")
    jump_stack.append(instr_address)       # remember JUMPZ to back patch later
    gen_instr("JUMPZ", "")


# <Expression> -> <Term> { + <Term> | - <Term> }, returns the type
def expression():
    left = term()
    while is_("+") or is_("-"):
        op = lexeme
        next_token()
        right = term()
        if left != "integer" or right != "integer":
            error("'" + op + "' is only allowed on integers")
        if op == "+":
            gen_instr("ADD", "")
        else:
            gen_instr("SUB", "")
    return left


# <Term> -> <Factor> { * <Factor> | / <Factor> }, returns the type
def term():
    left = factor()
    while is_("*") or is_("/"):
        op = lexeme
        next_token()
        right = factor()
        if left != "integer" or right != "integer":
            error("'" + op + "' is only allowed on integers")
        if op == "*":
            gen_instr("MUL", "")
        else:
            gen_instr("DIV", "")
    return left


# <Factor> -> - <Factor> | id | integer | true | false | ( <Expression> ), returns the type
def factor():
    if is_("-"):
        next_token()
        gen_instr("PUSHI", 0)              # -x is done as 0 - x
        if factor() != "integer":
            error("'-' is only allowed on integers")
        gen_instr("SUB", "")
        return "integer"
    elif is_("Identifier"):
        name = lexeme
        gen_instr("PUSHM", get_address(name))
        next_token()
        if is_("("):
            error("function calls are not allowed")
        return get_type(name)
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
        error("real numbers are not allowed")
    elif is_("("):
        next_token()
        expr_type = expression()
        match(")")
        return expr_type
    else:
        error("expected an expression but found '" + lexeme + "'")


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
