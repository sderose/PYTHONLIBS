#!/usr/bin/env python3
#
# parseExpr.py
# 2020-09-10: Written by Steven J. DeRose.
#
import sys
import os
import re
from enum import Enum

__metadata__ = {
    "title"        : "parseExpr",
    "rightsHolder" : "Steven J. DeRose",
    "creator"      : "http://viaf.org/viaf/50334488",
    "type"         : "http://purl.org/dc/dcmitype/Software",
    "language"     : "Python 3.7",
    "created"      : "2020-09-10",
    "modified"     : "2020-09-10",
    "publisher"    : "http://github.com/sderose",
    "license"      : "https://creativecommons.org/licenses/by-sa/3.0/"
}
__version__ = __metadata__['modified']


descr = """
=Description=

Parse an expression with bracketing characters, and make the corresponding tree.
Either hand it back as such, export it in some form, or pretty-print it.

For example:

    (S (NP (PRP It)) (VP (VBZ 's) (ADJP (RB that) (JJ easy))))

Can turn into a variety of forms, such as:

    (S
        (NP
            (PRP It)
        )
        (VP
            (VBZ s)
            (ADJP
                (RB that)
                (JJ easy)
            )
        )
        (. .)
    )

It gets parsed into this Python nested list:

    [ 'S',
      [ 'NP',
        [ 'PRP', 'It' ],
      ]
      [ 'VP',
        [ 'VBZ', 's' ],
        [ 'ADJP',
          [ 'RB', 'that' ],
          [ 'JJ', 'easy' ],
        ]
      ]
      [ '.', '.' ],
    ]

This can of course be exported in a ton of forms:
JSON, XML, pickle, Python or Perl nested lists (actual or declarations), etc.

It can handle some additional conventions, such as:

* Trailing operators such as *, +, and ?.
* Quoted or escaped delimiters.


=Related Commands=

`prettyPrintExpr`


=Known bugs and Limitations=


=History=

* 2020-09-10: Written by Steven J. DeRose.


=To do=


=Rights=

Copyright 2020-09-10 by Steven J. DeRose. This work is licensed under a
Creative Commons Attribution-Share-alike 3.0 unported license.
See [http://creativecommons.org/licenses/by-sa/3.0/ for more information].

For the most recent version, see [http://www.derose.net/steve/utilities]
or [https://github.com/sderose].


=Options=
"""


###############################################################################
#
def warning(msg):
    sys.stderr.write(msg + "\n")

class Typ(Enum):
    OPEN = 1
    LEAF = 2
    CLOSE = 3
    SUBLIST = 4

class ExprParser:
    pairs = [
        ( '(', ')' ),
        ( '[', ']' ),
        ( '{', '}' ),
    ]
    openBrackets = closeBrackets = ""
    pairMap = {}
    for p in pairs:
        openBrackets += p[0]
        closeBrackets += p[1]
        assert (p[0] not in pairMap and p[1] not in pairMap)
        pairMap[p[0]] = p[1]
        pairMap[p[1]] = p[0]

    escapes  = r'\\x[\da-fA-F][\da-fA-F]|\\\w|\\\\'
    dquote   = r'"([^"]|\\")+"'
    brackets = r'[%s]' % (re.sub(r'(.)', "\\\\\\1", openBrackets+closeBrackets))
    postOps  = r"\\*\\?\\+"
    sepExpr  = r'(%s)' % "|".join(
        #[ escapes, dquote, brackets, postOps ]
        [ brackets ]
    )
    sepExprC = None

    def __init__(self, expr):
        if (self.sepExprC is None):
            warning("The regex: " + self.sepExpr)
            self.sepExprC = re.compile(self.sepExpr)

        self.expr = expr
        self.root = []
        self.stack = [ self.root ]

        tokens = re.split(self.sepExprC, expr)
        warning("Expr: %s" % (expr))
        warning("Tokens: %s\n" % (tokens))

        # This creates nested lists. The first and last item in each
        # list are the open and close tokens for it; the rest are either
        # leaves or nested lists. So
        #     ( 1 2 3 ( 4 ( 5 6 ) 7 ) ( 8 ) 9 10 )
        # becomes like this, where "*" indicates a nested list:
        #     ( 1 2 3 *               *     9 10 )
        #             ==> ( 4 * 7 )   ==> ( 8 )
        #                     ==> ( 5 6 )
        #
        # Every item is a pair: a Typ plus a token-string or a list.
        #
        for t in tokens:
            if (t is None or t==''):  continue
            innerList = self.stack[-1]
            self.printLayer("Inner is: ", innerList)
            warning("%sToken: '%s'" % ("    " * len(self.stack), t))
            if (t in self.openBrackets):
                #warn(0, "    OPEN (from depth %d)" % (len(self.stack)))
                newLevel = [ (Typ.OPEN, t) ]
                self.printLayer("newLevel: ", newLevel)
                innerList.append( (Typ.SUBLIST, newLevel) )
                self.stack.append(newLevel)
                self.printLayer("after append: ", self.stack[-1])

            elif (t in self.closeBrackets):
                #warn(0, "    CLOSE (from depth %d)" % (len(self.stack)))
                self.printStack()
                if (len(self.stack) < 1):
                    warning("    NOTHING TO CLOSE!")
                elif (innerList[0][1].strip() != t.strip()):
                    warning("    MISMATCH: '%s' vs. '%s'." %
                        (self.stack[-1][1], t))
                else:
                    self.stack[-1].append( (Typ.CLOSE, t) )
                    self.stack.pop()
            else:
                #warn(0, "    LEAF")
                self.stack[-1].append( (Typ.LEAF, t) )

    def printStack(self):
        print("Stack depth: %d" % (len(self.stack)))
        for i in range(len(self.stack)):
            self.printLayer("Layer %d" % (i), self.stack[i])

    def printLayer(self, msg, oneList):
        buf = "    "
        for x in oneList:
            typ = x[0]
            tok = x[1]
            if (isinstance(tok, list)): buf += " *"
            else: buf += " '%s'" % (tok)
        print(msg + buf)

    def asOutline(self, iString="    "):
        buf = ""
        depth = 0
        for duple in self.traverse(self.root):
            if (duple[0] is Typ.OPEN):
                buf += (iString*depth + duple[1])
                depth += 1
            elif (duple[0] is Typ.LEAF):
                buf += (iString*depth + duple[1])
            elif (duple[0] is Typ.CLOSE):
                depth -= 1
                buf += (iString*depth + duple[1])
        return buf

    def asString(self):
        buf = ""
        for duple in self.traverse(self.root):
            buf += duple[1]
        return buf

    def asSexp(self):
        raise NotImplementedError

    def traverse(self, node):
        if (not isinstance(node, list)): return node
        for ch in node:  # (includes the first/open and last/close items)
            yield self.traverse(ch)


###############################################################################
# Main
#
if __name__ == "__main__":
    import argparse
    def processOptions():
        try:
            from BlockFormatter import BlockFormatter
            parser = argparse.ArgumentParser(
                description=descr, formatter_class=BlockFormatter)
        except ImportError:
            parser = argparse.ArgumentParser(description=descr)

        parser.add_argument(
            "--color",  # Don't default. See below.
            help='Colorize the output.')
        parser.add_argument(
            "--iencoding", "--input-encoding", type=str, metavar="E", default="utf-8",
            help='Assume this character set for input files. Default: utf-8.')
        parser.add_argument(
            "--quiet", "-q", action="store_true",
            help='Suppress most messages.')
        parser.add_argument(
            "--unicode", action="store_const",  dest='iencoding',
            const='utf8', help='Assume utf-8 for input files.')
        parser.add_argument(
            "--verbose", "-v", action="count", default=0,
            help='Add more messages (repeatable).')
        parser.add_argument(
            "--version", action="version", version=__version__,
            help='Display version information, then exit.')

        parser.add_argument(
            'files', type=str,
            nargs=argparse.REMAINDER,
            help='Path(s) to input file(s)')

        args0 = parser.parse_args()
        if (args0.color is None):
            args0.color = ("CLI_COLOR" in os.environ and sys.stderr.isatty())
        #lg.setColors(args0.color)
        #if (args0.verbose): lg.setVerbose(args0.verbose)
        return(args0)

    ###########################################################################
    #
    args = processOptions()

    while(True):
        rec = sys.stdin.readline()
        if (rec == ''): break
        print("Rec read: '%s'." % (rec))
        xp = ExprParser(rec)
        print(xp.asOutline())

    if (not args.quiet):
        warning("Done.")
