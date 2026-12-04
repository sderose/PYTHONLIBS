#!/usr/bin/env python3
#
# formatterStringRegex.py
# 2020-09-02: Written by Steven J. DeRose.
#
import sys
import re

__metadata__ = {
    "title"        : "formatterStringRegex",
    "rightsHolder" : "Steven J. DeRose",
    "creator"      : "http://viaf.org/viaf/50334488",
    "type"         : "http://purl.org/dc/dcmitype/Software",
    "language"     : "Python 3.7",
    "created"      : "2020-09-02",
    "modified"     : "2020-09-02",
    "publisher"    : "http://github.com/sderose",
    "license"      : "https://creativecommons.org/licenses/by-sa/3.0/"
}
__version__ = __metadata__['modified']


descr = """
=Description=

This script provides several functions to check Python "format" strings, in
both styles:

* Old:  %-12.4f
* New:  0<+12,4f

Python formatter strings specify how a data item is layed out, commonly for
display. For example:

    print("Entry: %12.4f" % (entropy))

The codes are called the "Format Specification Mini-Language"
[https://docs.python.org/dev/library/string.html#formatspec].

This code provides and tests a regex to check code and string validity.

==Methods and variables==

For old-style formats (%-codes):

* _format_spec_old is a string containing a regex to match a single
format item.

* _format_item_old adds "^" and "$" to the regex, so it only matches
if the '''entire''' string is a single format item.

* is_format_item_old(s) returns True iff the string is a single format item.

* remainder_old(s) returns the string with all format items removed.

* is_format_string_old(s): returns True if after removing all format items,
ther are no "%" characters left in s.

For new-style formats: exactly the same, but with "new" substituted for "old"

==The grammar==

The doc for Python 3.7 (see
[https://docs.python.org/3.7/library/string.html#formatstrings])
says the grammar of the new format strings is:

    replacement_field ::=
        "{" [field_name] ["!" conversion] [":" format_spec] "}"
    field_name        ::=  arg_name ("." attribute_name | "[" element_index "]")*
    arg_name          ::=  [identifier | digit+]
    attribute_name    ::=  identifier
    element_index     ::=  digit+ | index_string
    index_string      ::=  <any source character except "]"> +
    conversion        ::=  "r" | "s" | "a"
    format_spec       ::=  <described in the next section>

The referenced "format spec" (see
[https://docs.python.org/dev/library/string.html#formatstrings]), is:

    format_spec     ::=
        [[fill]align][sign][#][0][width][grouping_option][.precision][type]
    fill            ::=  <any character>
    align           ::=  "<" | ">" | "=" | "^"
    sign            ::=  "+" | "-" | " "
    width           ::=  digit+
    grouping_option ::=  "_" | ","
    precision       ::=  digit+
    type            ::=  "b" | "c" | "d" | "e" | "E" | "f" | "F" | "g" | "G" | "n" | "o" | "s" | "x" | "X" | "%"

I have not yet found a grammer for the old strings in the Python doc,
thought it's probably there somewhere.


=Known bugs and limitations=

I haven't updated this to include the entire {} syntax -- right now it
incorrectly check jsut the "format_spec" part when doing the "new" syntax.


=References=

* [https://stackoverflow.com/questions/5082452/string-formatting-vs-format-vs-string-literal]


=History=

* 2020-09-02: Written by Steven J. DeRose.


=Rights=

I dedicate this work to the Public Domain.


=Options=
"""


###############################################################################
#
def warning(msg):
    sys.stderr.write(msg + "\n")


###############################################################################
# Old syntax
# "the old %-formatting" aka "string interpolation"
#     does Python doc give that syntax anywhere?
#
_format_spec_old = r"%%|%-?(\d+(\.\d+)?)?[bdeEfFgGosxX]"
_format_item_old = re.compile(r'^%s$' % (_format_spec_old))

def is_format_item_old(s):
    return re.match(_format_item_new, s) or re.match(_format_item_old, s)

def is_format_string_old(s):
    s2 = remainder_old(s)
    return ("%" not in s2)

def remainder_old(s):
    return re.sub(_format_spec_old, '', s)


###############################################################################
# New syntax
#
_fill         = r"."
_align        = r"[<>=^]"
_sign         = r"[-+]"
_width        = r"\d+"
_gr           = r"[_,]"
_precision    = r"\d+"
_type         = r"[bcdeEfFgGnosxX%]"
_format_spec_new  = "".join(
    [_fill,_align,_sign,r'#','0',_width,_gr,_precision,_type])
_format_item_new = re.compile(r'^%s$' % (_format_spec_new))

def is_format_item_new(s):
    return re.match(_format_item_new, s)

def is_format_string_new(s):
    s2 = remainder_new(s)
    return ("%" not in s2)

def remainder_new(s):
    return re.sub(_format_spec_new, '', s)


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
            "--quiet", "-q", action="store_true",
            help='Suppress most messages.')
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
        return(args0)

    ###########################################################################
    #
    args = processOptions()

    examples = [
        "%s",
        "%-12s",
        "%<14.4f",
    ]

    print("Enter format strings:")
    while (True):
        rec = sys.stdin.readline()
        if (rec == ""): break
        print(rec)
        okOld = is_format_string_old(rec)
        okNew = is_format_string_new(rec)
        print("    Is legit:  old: %s, new %s" %(okOld, okNew))
        print("    old remainder: %s" % (remainder_old(rec)))
        print("    new remainder: %s" % (remainder_new(rec)))
