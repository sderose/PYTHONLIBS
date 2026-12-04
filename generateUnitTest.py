#!/usr/bin/env python3
#
# generateUnitTest.py
# 2024-09-17: Written by Steven J. DeRose.
#
#import sys
#import os
#import codecs
import inspect
import logging
from typing import get_type_hints, NamedTuple, List, Tuple, Any
import random
import string
import re

import basedom
from basedom import Document, Element, Attr

lg = logging.getLogger("generateUnitTest.py")

__metadata__ = {
    "title"        : "generateUnitTest.py",
    "description"  : "",
    "rightsHolder" : "Steven J. DeRose",
    "creator"      : "http://viaf.org/viaf/50334488",
    "type"         : "http://purl.org/dc/dcmitype/Software",
    "language"     : "Python 3.9",
    "created"      : "2024-09-17",
    "modified"     : "2024-09-17",
    "publisher"    : "http://github.com/sderose",
    "license"      : "https://creativecommons.org/licenses/by-sa/3.0/"
}
__version__ = __metadata__["modified"]

descr = """
=Name=

generateUnitTest.py

=Description=

Go over a single library, and find all its methods and properties (you can
exclude inherited ones and/or dunders). For each one, generate unittest
code that checks for:
* incorrect type for each argument (where a type-hint is present)
* incorrect return type.

A random erroneous type is chosen for each argument, with a random of preset
value (at option).

The test used is assertRaises(Exception, expr). You can of course edit in
different exceptions (like TypeError) where desired.


==Usage==

    generateUnitTest.py [options] [files]

# Example usage:
class ExampleClass:
    def __init__(self):
        self._value = 0

    def method1(self, x: int, y: str) -> float:
        return float(x)

    @property
    def value(self) -> int:
        return self._value

    def __len__(self) -> int:
        return self._value

print(extract_class_members(ExampleClass, include_inherited=True, include_dunders=True))
print(generate_class_unit_tests(ExampleClass, include_inherited=True, include_dunders=True))


=See also=


=Known bugs and Limitations=

* Should at least generate a stub setUp() that allocates the class.

* Does not check for passing None, and does not know about Optional arguments.

* Does not test all incorrect types, butt just a random one.

* Does not know about methods that are just there to prevent inheritance,
such as by raising an exception in a subclass where it isn't supported (yes,
that's not supposed to happen; it does).

* Doesn't know about meta-hints like Union, List[subtype], etc.

* Does not do any needed setUp, such as creating objects of the class to
operate on in the first place.

* Does not offer control over what exception it expects methods to raise;
it just looks for Exception generically.

* Does not do the flip-side, of testing a range of legitimate calls. This is
just to help cover a wide range of stuff that *shouldn't* happen. And you
may not want to bother about some cases -- you can of course delete those manually.

=To do=


=History=

* 2024-09-17: Written by Steven J. DeRose (and Claude 3.5).


=Rights=

Copyright 2024-09-17 by Steven J. DeRose. This work is licensed under a
Creative Commons Attribution-Share-alike 3.0 unported license.
See [http://creativecommons.org/licenses/by-sa/3.0/] for more information.

For the most recent version, see [http://www.derose.net/steve/utilities]
or [https://github.com/sderose].


=Options=
"""

okValues = {
    bool:       True,
    int:        0,
    float:      3.14,
    str:        'aardvark',
    Document:   None,           ### TODO Generate these somewhere
    Element:    None,
    Attr:       None,
}


class ParamInfo(NamedTuple):
    """A triple for the "inspect" info on a single parameter.
    """
    name: str
    type: Any
    default: Any

def get_method_info(method) -> List[ParamInfo]:
    """Gather info on all of a method's parameters.
    """
    signature = inspect.signature(method)
    type_hints = get_type_hints(method)

    params = []
    for name, param in signature.parameters.items():
        param_info = ParamInfo(
            name=name,
            type=type_hints.get(name, None),
            default=param.default if param.default is not param.empty else None
        )
        params.append(param_info)

    return params

# What types to substitute to provoke Exceptions.
#
all_types = set([int, float, str, bool, list])

# What characters to include in random strings.
#
char_list = string.ascii_letters + string.digits

def generate_bad_value(param_type, random_values: bool = False,
    minint:int=-1000, maxint:int=1000, minlen:int=0, maxlen:int=100):
    """Return a value that is NOT of the specified param_type.
    """
    chosen_type = random.choice(list(all_types - set([param_type])))

    if random_values:
        if chosen_type == int:
            return random.randint(minint, maxint)
        elif chosen_type == float:
            return random.uniform(minint, maxint)
        elif chosen_type == str:
            return ''.join(random.choices(char_list, k=random.randint(minlen, maxlen)))
        elif chosen_type == bool:
            return random.choice([True, False])
        elif chosen_type == list:
            return [random.randint(1, 100) for _ in range(random.randint(0, maxlen))]
    else:
        if chosen_type == int:
            return 42
        elif chosen_type == float:
            return 3.14
        elif chosen_type == str:
            return "test_string"
        elif chosen_type == bool:
            return True
        elif chosen_type == list:
            return [1, 2, 3]

def generate_good_value(param_type):
    """How do we get legit values for objects?
    """
    if param_type in okValues: return okValues[param_type]
    return 1

def generate_unit_test(method, method_name):
    """For a single method, get all its arguments and generate a lot of
    bad-parameter tests.
    """
    params = get_method_info(method)
    return_type = get_type_hints(method).get('return', None)

    test_cases = []

    # Test case: provide wrong types for arguments.
    # Generate a case for each parameter being the one to be wrong.
    #
    for paramToWhack, _param in enumerate(params):
        thisCase = f"self.assertRaises(Exception, {method_name}("
        for curParam, p in enumerate(params):
            if (curParam > 0): thisCase += ", "
            if curParam == paramToWhack:
                val = generate_bad_value(p.type)
            else:
                if (p.default is not None): val = p.default
                else: val = generate_good_value(p.type)
                thisCase += f"{p.name}={val}"
        test_cases.append(thisCase)

    # Test case: check return type
    if return_type:
        thisCase = f"self.assertTrue(isinstance({method_name}("
        for curParam, p in enumerate(params):
            if (curParam > 0): thisCase += ", "
            if (p.default is not None): val = p.default
            else: val = generate_good_value(p.type)
            thisCase += f"{p.name}={val}"
        thisCase += f"), {return_type.__name__})"
        test_cases.append(thisCase)

    clean_name = re.sub(r"[^\w]", "_", method_name)
    test_method = f"""
def test_{clean_name}(self):
    {chr(10).join(f"    {case}" for case in test_cases)}
"""
    return test_method


###############################################################################
#
def extract_class_members(cls: type, include_inherited: bool = False,
    include_dunders: bool = False) -> List[Tuple[str, Any]]:
    """Find all the methods and properties for a class,
    that we want to test.
    """
    members = []
    for name, member in inspect.getmembers(cls):
        # Skip if it's not inherited and we're not including inherited
        if not include_inherited and name not in cls.__dict__:
            continue

        # Skip if it's a dunder and we're not including dunders
        if not include_dunders and name.startswith('__') and name.endswith('__'):
            continue

        # Include methods and properties
        if inspect.isfunction(member) or inspect.ismethod(member) or isinstance(member, property):
            members.append((name, member))

    return members

def generate_class_unit_tests(cls: type, include_inherited: bool = False,
    include_dunders: bool = False) -> str:
    """Fetch the class members to test, and generate the tests for them.
    """
    members = extract_class_members(cls, include_inherited, include_dunders)

    class_tests = []
    for name, member in members:
        if inspect.isfunction(member) or inspect.ismethod(member):
            # For methods, we can use our existing generate_unit_test function
            method_test = generate_unit_test(member, f"self.obj.{name}")
            class_tests.append(method_test)
        elif isinstance(member, property):
            # For properties, we'll create a simple test to ensure they can be accessed
            class_tests.append(f"""
    def test_{name}_property(self):
        try:
            _value = self.obj.{name}
        except Exception as e:
            self.fail(f"Accessing property {name} raised: {{e}}")
""")

    setup_method = f"""
    def setUp(self):
        self.obj = {cls.__name__}()
"""

    all_tests = '\n'.join(class_tests)

    full_test_class = f"""
#!/usr/bin/env python3
# (bad-type tests generated by 'generateUnitTest')
#
import unittest

class Test{cls.__name__}(unittest.TestCase):
{setup_method}
{all_tests}

if __name__ == '__main__':
    unittest.main()
"""
    return full_test_class


###############################################################################
# Main
#
if __name__ == "__main__":
    import argparse

    def processOptions() -> argparse.Namespace:
        try:
            from BlockFormatter import BlockFormatter
            parser = argparse.ArgumentParser(
                description=descr, formatter_class=BlockFormatter)
        except ImportError:
            parser = argparse.ArgumentParser(description=descr)

        parser.add_argument(
            "--dunders", action="store_true",
            help="Include __ methods.")
        parser.add_argument(
            "--inherited", action="store_true",
            help="Include inherited items.")
        parser.add_argument(
            "--list", action="store_true",
            help="Just show the method signatures, don't generate tests.")
        parser.add_argument(
            "--quiet", "-q", action="store_true",
            help="Suppress most messages.")
        parser.add_argument(
            "--verbose", "-v", action="count", default=0,
            help="Add more messages (repeatable).")
        parser.add_argument(
            "--version", action="version", version=__version__,
            help="Display version information, then exit.")

        parser.add_argument(
            "classNames", type=str, nargs=argparse.REMAINDER,
            help="Path(s) to input file(s)")

        args0 = parser.parse_args()
        if (lg and args0.verbose):
            logging.basicConfig(level=logging.INFO - args0.verbose)

        return(args0)


    ###########################################################################
    #
    args = processOptions()

    print(generate_class_unit_tests(
        basedom.Attr,
        include_inherited=args.inherited,
        include_dunders=args.dunders
    ))
