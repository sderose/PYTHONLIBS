#!/usr/bin/env python3
#
# FieldChoices.py: Basic operations on CSV-ish files.
# 2023-08-23: Written by Steven J. DeRose (started inside analyzeCSV.py).
#
#import sys
#import os
#import codecs
from collections import namedtuple
from enum import Enum
from typing import List  # , IO, Dict,
import logging

#import fsplit
from fsplit import DatatypeHandler

lg = logging.getLogger("analyzeCSV.py")
dtHandler = DatatypeHandler()

__metadata__ = {
    "title"        : "FieldChoices",
    "description"  : "Basic operations on CSV-ish files.",
    "rightsHolder" : "Steven J. DeRose",
    "creator"      : "http://viaf.org/viaf/50334488",
    "type"         : "http://purl.org/dc/dcmitype/Software",
    "language"     : "Python 3.9",
    "created"      : "2023-08-23",
    "modified"     : "2024-03-23",
    "publisher"    : "http://github.com/sderose",
    "license"      : "https://creativecommons.org/licenses/by-sa/3.0/"
}
__version__ = __metadata__["modified"]

descr = """
=Name=
FieldChoices: Support data item/subitem extractions to support sorting,
conversions, etc.


=Description=

Given a group of fields, and a specification for which of them (or which parts
of them) to extract, parse the spec and do the extraction.

Support options syntax to choose which fields to use, such as for
sort keys, projection, etc.
Modelled on *nix cut, paste, sort, etc.; but consistent I hope.

===FieldChoices===

A FieldChoices object is a list of at least one definition of how to construct
a field.

===FieldChoice===

Each FieldChoice in such a list consists of at least one *Component* to be
assembled to make a value, and a name for each (which may be defaulted).
This is similar to the items within a SQL SELECT like:

    SELECT (concat(firstName, "#", lastName)) from myTable as fullName

Each Component can be one of several things:

    * A quoted literal.

    * A FieldIdent, which can be a name or number (not all data formats support both).
At this time, non-positive numbers are not supported.

    * A FieldIdent plus a PartSpec, which can have a starting and ending
    character offset into the field's data (this would typically only be used
    with fields construed as strings. These look like regex {i,j} notation.

    * With data formats that support a notion of fully-ordered fields (for example,
serialized formats such as CSV, or lists, tuples, and ordereddict objects in Python),
a Range, which is a (start, end) pair, separated by a hyphen,
where the start and end are each a FieldIdent as just described (no PartSpec). The start defaults to 1, and the end to the last available field, so these are all
permitted:
        3-5
        3-
        -2

    * In the future other ways to select parts of fields may be added, such as:

        * Applying a regex change or normalization
        * Extracting mantissa, exponent, sign, complex, or real parts
        * Casting, for example to boolean
        * Mapping enums between names and numbers
        * Padding numbers so they compare ok as strings
        * Dealing with dates and their components
        * ...

Components that do not specify a name, default to the same name if they choose
a single field, or "comp_" and a number otherwise.


=*nix commands that do similar things=

==cut==
    -b list
    -c list
    -f list

    The list option argument is a comma or whitespace separated set of numbers and/or number ranges.
 Number ranges consist of a number, a dash (‘-’), and a second number and select the columns or
 fields from the first number to the second, inclusive.  Numbers or number ranges may be preceded by
 a dash, which selects all columns or fields from 1 to the last number.  Numbers or number ranges may
 be followed by a dash, which selects all columns or fields from the last number to the end of the
 line.  Numbers and number ranges may be repeated, overlapping, and in any order.  If a field or
 column is specified multiple times, it will appear only once in the output.  It is not an error to
 select columns or fields not present in the input line.
=Known bugs and Limitations=


==join==
    -o list
The -o option specifies the fields that will be output from each
file for each line with matching join fields.  Each element of
list has either the form file_number.field, where file_number is
a file number and field is a field number, or the form ‘0’
(zero), representing the join field.  The elements of list must
be either comma (‘,’) or whitespace separated.  (The latter
requires quoting to protect it from the shell, or, a simpler
approach is to use multiple -o options.)


==sort (cf msort and tsort)==
    -k field1[,field2], --key=field1[,field2]
Define a restricted sort key that has the starting position
field1, and optional ending position field2 of a key field.  The
-k option may be specified multiple times, in which case
subsequent keys are compared when earlier keys compare equal.

The arguments field1 and field2 have the form m.n (m,n > 0) and can be
 followed by one or more of the modifiers b, d, f, i, n, g, M and r, which
 correspond to the options discussed above.  When b is specified it
 applies only to field1 or field2 where it is specified while the rest of
 the modifiers apply to the whole key field regardless if they are
 specified only with field1 or field2 or both.  A field1 position
 specified by m.n is interpreted as the nth character from the beginning
 of the mth field.  A missing .n in field1 means ‘.1’, indicating the
 first character of the mth field; if the -b option is in effect, n is
 counted from the first non-blank character in the mth field; m.1b refers
 to the first non-blank character in the mth field.  1.n refers to the nth
 character from the beginning of the line; if n is greater than the length
 of the line, the field is taken to be empty.

 nth positions are always counted from the field beginning, even if the
 field is shorter than the number of specified positions.  Thus, the key
 can really start from a position in a subsequent field.

 A field2 position specified by m.n is interpreted as the nth character
 (including separators) from the beginning of the mth field.  A missing .n
 indicates the last character of the mth field; m = 0 designates the end
 of a line.  Thus the option -k v.x,w.y is synonymous with the obsolete
 option +v-1.x-1 -w-1.y; when y is omitted, -k v.x,w is synonymous with
 +v-1.x-1 -w.0.  The obsolete +pos1 -pos2 option is still supported,
 except for -w.0b, which has no -k equivalent.


 ==uniq==
     -f num, --skip-fields num
Ignore the first num fields in each input line when doing
comparisons.  A field is a string of non-blank characters
separated from adjacent fields by blanks.  Field numbers are one
based, i.e., the first field is field one.


==colrm==
    start end


====


=To do=


=History=

* 2023-08-23: Written by Steven J. DeRose.
* 2024-03-23: Split out of analyzeCSV.py.


=Rights=

Copyright 2023-08-23 by Steven J. DeRose. This work is licensed under a
Creative Commons Attribution-Share-alike 3.0 unported license.
See [http://creativecommons.org/licenses/by-sa/3.0/] for more information.

For the most recent version, see [http://www.derose.net/steve/utilities]
or [https://github.com/sderose].


=Options=

"""


###############################################################################
#
OneFieldChoice = namedtuple(
    "OneFieldChoice",
    [ "Num", "Name", "Start", "End", "Reverse" ]
)

class FieldChoices(List):
    def __init__(self, fieldChoiceSpec:List):
        self.fieldSpecs = []
        if (isinstance(fieldChoiceSpec, str)):
            items = fieldChoiceSpec.strip(', ').split(sep=",")
            for item in items:
                self.fieldSpecs.append(Component(item))
        elif (isinstance(fieldChoiceSpec, list)):
            for _i, wh in enumerate(fieldChoiceSpec):
                if (isinstance(wh, OneFieldChoice)):
                    self.fieldSpecs.append(wh)
                else:
                    self.fieldSpecs.append(Component(wh))
        else:
            raise ValueError("FieldChoices takes str, list[str|OneFieldChoice].")

    def tostring(self) -> str:
        buf = ""
        for fs in self.fieldSpecs:
            assert isinstance(fs, Component)
            buf += fs.tostring() + "\n"
        return buf


###############################################################################
#
class FieldChoice(List):
    pass

class ComponentType(Enum):
    FIELD   = 1
    FRANGE  = 2
    FRAG    = 3
    LITERAL = 4

class Component:
    def __init__(self, s:str):
        self.ctype:ComponentType = None
        self.data1 = None
        self.data2 = None
        self.offset1 = 0
        self.offset2 = 0

        self.parse(s)

    def parse(self, s:str):
        """Parse something like N, N-M, "foo", or N.i-j.
        """
        if ("-" in s):  # range of fields
            f0, f1 = s.split("-")
            for fnum in range(int(f0), int(f1+1)):
                yield OneFieldChoice(fnum, None, None, None)  # TODO FIX !!!
        elif ("." in s):
            f, o = s.split(sep=".")
            try:
                fnum = int(f)
                offset = int(o)
                return OneFieldChoice(fnum, None, offset, None)
            except ValueError:
                return OneFieldChoice(-1, f, offset, None)

    def tostring(self) -> str:
        if (self.ctype == ComponentType.LITERAL):
            return '"%s"' % (self.data1)
        elif (self.ctype == ComponentType.FIELD):
            return '"%s"' % (self.data1)
        elif (self.ctype == ComponentType.FRANGE):
            return '"%s-%s"' % (self.data1, self.data1)
        elif (self.ctype == ComponentType.FRAG):
            return '"%s.%d-%d"' % (self.data1, self.offset1, self.offset2)
        else:
            assert False
