# main.py - CPSC 323 Assignment 2: Syntax Analyzer (Recursive Descent Parser) for Rat26F


import sys
from lexer import lexer
 
PRINT_RULES = True                      # switch: print production rules or not
source = ""                             # whole input file
pos = 0                                 # where the lexer reads next
token_type = ""                         # current token type
lexeme = ""                             # current lexeme
line = 1                                # current line number
prev_lexeme = ""                        # last token read (for error messages)
prev_line = 1                           # line of the last token
out = None                              # output file


# Print a production rule if the switch is on
def rule(text):
    if PRINT_RULES:
        out.write("     " + text + "\n")

# Get the next token (skip comments) and print it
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
    out.write("Token: " + token_type.ljust(12) + "Lexeme: " + lexeme + "\n")


# Print an error message and stop
def error(expected):
    if token_type == "Unclosed Comment":
        msg = "Lexical error at line " + str(line) + ": comment starts with '!' but is never closed"
    elif token_type == "Unknown":
        msg = "Lexical error at line " + str(line) + ": invalid token '" + lexeme + "'"
    elif token_type == "EOF" and prev_lexeme == "":
        msg = "Syntax error: the file is empty, expected " + expected
    elif token_type == "EOF":
        msg = "Syntax error: file ended too early, expected " + expected + " after '" + prev_lexeme + "' (line " + str(prev_line) + ")"
    else:
        msg = "Syntax error at line " + str(line) + ": expected " + expected
        if prev_lexeme != "":
            msg += " after '" + prev_lexeme + "' (line " + str(prev_line) + ")"
        msg += " but found " + token_type + " '" + lexeme + "'"
    out.write("\n" + msg + "\n")
    out.close()
    print(msg)
    sys.exit(1)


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

# True if current token is integer / boolean / real
def is_qualifier():
    return is_("integer") or is_("boolean") or is_("real")


# True if current token can start a statement
def is_statement():
    return is_("Identifier") or is_("{") or is_("if") or is_("return") or is_("put") or is_("get") or is_("while")

# R1. <Rat26F> -> <Opt Function Definitions> @ <Opt Declaration List> @ <Statement List>
def rat26f():
    rule("<Rat26F> -> <Opt Function Definitions> @ <Opt Declaration List> @ <Statement List>")
    if is_("function"):
        rule("<Opt Function Definitions> -> <Function Definitions>")
    else:
        rule("<Opt Function Definitions> -> <Empty>")
    while is_("function"):
        rule("<Function Definitions> -> <Function> <Function Definitions Prime>")
        function_def()
        if is_("function"):
            rule("<Function Definitions Prime> -> <Function Definitions>")
        else:
            rule("<Function Definitions Prime> -> <Empty>")
    match("@")
    declaration_list()
    match("@")
    statement_list()
    if token_type != "EOF":
        error("end of file")


# R4. <Function> -> function <Identifier> ( <Opt Parameter List> ) <Opt Declaration List> <Body>
def function_def():
    rule("<Function> -> function <Identifier> ( <Opt Parameter List> ) <Opt Declaration List> <Body>")
    match("function")
    match("Identifier")
    match("(")
    if is_("Identifier"):
        rule("<Opt Parameter List> -> <Parameter List>")
        rule("<Parameter List> -> <Parameter> <Parameter List Prime>")
        parameter()
        while is_(","):
            rule("<Parameter List Prime> -> , <Parameter List>")
            match(",")
            parameter()
        rule("<Parameter List Prime> -> <Empty>")
    else:
        rule("<Opt Parameter List> -> <Empty>")
    match(")")
    declaration_list()
    rule("<Body> -> { <Statement List> }")
    match("{")
    statement_list()
    match("}")

# R7. <Parameter> -> <IDs> <Qualifier>
def parameter():
    rule("<Parameter> -> <IDs> <Qualifier>")
    ids()
    qualifier()
 
# R8. <Qualifier> -> integer | boolean | real
def qualifier():
    if not is_qualifier():
        error("integer, boolean or real")
    rule("<Qualifier> -> " + lexeme.lower())
    next_token()


# R10-R12. <Opt Declaration List>: zero or more "<Qualifier> <IDs> ;"
def declaration_list():
    if is_qualifier():
        rule("<Opt Declaration List> -> <Declaration List>")
    else:
        rule("<Opt Declaration List> -> <Empty>")
    while is_qualifier():
        rule("<Declaration List> -> <Declaration> ; <Declaration List Prime>")
        rule("<Declaration> -> <Qualifier> <IDs>")
        qualifier()
        ids()
        match(";")
        if is_qualifier():
            rule("<Declaration List Prime> -> <Declaration List>")
        else:
            rule("<Declaration List Prime> -> <Empty>")
 
# R13. <IDs> -> <Identifier> <IDs Prime>,  <IDs Prime> -> , <IDs> | <Empty>
def ids():
    rule("<IDs> -> <Identifier> <IDs Prime>")
    match("Identifier")
    while is_(","):
        rule("<IDs Prime> -> , <IDs>")
        match(",")
        match("Identifier")
    rule("<IDs Prime> -> <Empty>")


# R14. <Statement List> -> <Statement> <Statement List Prime>
def statement_list():
    rule("<Statement List> -> <Statement> <Statement List Prime>")
    statement()
    while is_statement():
        statement()
    rule("<Statement List Prime> -> <Empty>")
 
# R15-R22. <Statement> -> <Compound> | <Assign> | <If> | <Return> | <Print> | <Scan> | <While>
def statement():
    if is_("{"):
        rule("<Statement> -> <Compound>")
        rule("<Compound> -> { <Statement List> }")
        match("{")
        statement_list()
        match("}")
    elif is_("Identifier"):
        rule("<Statement> -> <Assign>")
        rule("<Assign> -> <Identifier> = <Expression> ;")
        match("Identifier")
        match("=")
        expression()
        match(";")
    elif is_("if"):
        rule("<Statement> -> <If>")
        rule("<If> -> if ( <Condition> ) <Statement> <If Prime>")
        match("if")
        match("(")
        condition()
        match(")")
        statement()
        if is_("else"):
            rule("<If Prime> -> else <Statement> fi")
            match("else")
            statement()
        else:
            rule("<If Prime> -> fi")
        match("fi")
    elif is_("return"):
        rule("<Statement> -> <Return>")
        match("return")
        if is_(";"):
            rule("<Return> -> return ;")
        else:
            rule("<Return> -> return <Expression> ;")
            expression()
        match(";")
    elif is_("put"):
        rule("<Statement> -> <Print>")
        rule("<Print> -> put ( <Expression> ) ;")
        match("put")
        match("(")
        expression()
        match(")")
        match(";")
    elif is_("get"):
        rule("<Statement> -> <Scan>")
        rule("<Scan> -> get ( <IDs> ) ;")
        match("get")
        match("(")
        ids()
        match(")")
        match(";")
    elif is_("while"):
        rule("<Statement> -> <While>")
        rule("<While> -> while ( <Condition> ) <Statement>")
        match("while")
        match("(")
        condition()
        match(")")
        statement()
    else:
        error("a statement")


# R23-R24. <Condition> -> <Expression> <Relop> <Expression>
def condition():
    rule("<Condition> -> <Expression> <Relop> <Expression>")
    expression()
    if lexeme not in ["==", "!=", ">", "<", "<=", ">="]:
        error("a relational operator")
    rule("<Relop> -> " + lexeme)
    next_token()
    expression()

# R25. <Expression> -> <Term> <Expression Prime>,  <Expression Prime> -> + <Term> <Expression Prime> | - ... | <Empty>
def expression():
    rule("<Expression> -> <Term> <Expression Prime>")
    term()
    while is_("+") or is_("-"):
        rule("<Expression Prime> -> " + lexeme + " <Term> <Expression Prime>")
        next_token()
        term()
    rule("<Expression Prime> -> <Empty>")


# R26. <Term> -> <Factor> <Term Prime>,  <Term Prime> -> * <Factor> <Term Prime> | / ... | <Empty>
def term():
    rule("<Term> -> <Factor> <Term Prime>")
    factor()
    while is_("*") or is_("/"):
        rule("<Term Prime> -> " + lexeme + " <Factor> <Term Prime>")
        next_token()
        factor()
    rule("<Term Prime> -> <Empty>")

# R27-R28. <Factor> -> - <Primary> | <Primary>
def factor():
    if is_("-"):
        rule("<Factor> -> - <Primary>")
        next_token()
    else:
        rule("<Factor> -> <Primary>")
 
    if is_("Identifier"):
        rule("<Primary> -> <Identifier> <Primary Prime>")
        next_token()
        if is_("("):
            rule("<Primary Prime> -> ( <IDs> )")
            match("(")
            ids()
            match(")")
        else:
            rule("<Primary Prime> -> <Empty>")
    elif is_("Integer") or is_("Real") or is_("true") or is_("false"):
        rule("<Primary> -> " + lexeme)
        next_token()
    elif is_("("):
        rule("<Primary> -> ( <Expression> )")
        match("(")
        expression()
        match(")")
    else:
        error("an Identifier, number, true, false or '('")


# Read the file, parse it, write the output file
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
    out.write("\nParsing finished: no syntax errors.\n")
    out.close()
    print("No syntax errors. Output written to " + out_name)
 
 
if __name__ == "__main__":
    main()