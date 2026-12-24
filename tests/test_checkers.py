# Copyright 2011-2014 Google Inc.
# Copyright 2018 Tim Hatch
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import logging
import re
from unittest import TestCase

from pygments.token import Name, Punctuation, Text, Token

from regexlint.checkers import (
    bygroups_check_no_capture_group_in_repetition,
    bygroups_check_no_python_named_capture_groups,
    bygroups_check_overlap,
    bygroups_check_toknum,
    check_bad_flags,
    check_charclass_case_insensitive_overlap,
    check_charclass_homogeneous_ranges,
    check_charclass_len,
    check_charclass_negation,
    check_charclass_overlap,
    check_charclass_simplify,
    check_dot_newline_alternation,
    check_multiline_anchors,
    check_nested_quantifier_redos,
    check_no_bels,
    check_no_consecutive_dots,
    check_no_empty_alternations,
    check_prefix_ordering,
    check_quantified_lookaround,
    check_redundant_lookaround,
    check_redundant_noncapturing_group,
    check_redundant_repetition,
    check_redundant_whitespace_alternation,
    check_single_char_alternation,
    check_single_character_classes,
    check_suspicious_anchors,
    check_unescaped_braces,
    check_unnecessary_escape,
    groups_check_superfluous_capture,
    manual_check_for_empty_string_match,
    run_all_checkers,
)
from regexlint.parser import Regex, fmttree


class CheckersTests(TestCase):
    def test_empty_alternation(self):
        r = Regex.get_parse_tree(r"(a|)")
        print("\n".join(fmttree(r)))
        errs = []
        check_no_empty_alternations(r, errs)
        self.assertEqual(len(errs), 1)

    def test_empty_alternation_in_root(self):
        # special case because linenum is bogus on root.
        r = Regex.get_parse_tree(r"a|")
        print("\n".join(fmttree(r)))
        errs = []
        check_no_empty_alternations(r, errs)
        self.assertEqual(len(errs), 1)

    def test_out_of_order_alternation_in_root(self):
        r = Regex.get_parse_tree(r"a|ab")
        print("\n".join(fmttree(r)))
        errs = []
        check_prefix_ordering(r, errs)
        self.assertEqual(len(errs), 1)

    def test_out_of_order_alternation_longer(self):
        r = Regex.get_parse_tree(r"(a|ab|c)")
        print("\n".join(fmttree(r)))
        errs = []
        check_prefix_ordering(r, errs)
        self.assertEqual(len(errs), 1)

    def test_out_of_order_alternation_location(self):
        r = Regex.get_parse_tree(r"(foo|bar|@|@@)")
        print("\n".join(fmttree(r)))
        errs = []
        check_prefix_ordering(r, errs)
        self.assertEqual(len(errs), 1)
        # location of the second one.
        self.assertEqual(errs[0][2], 11)

    def test_out_of_order_alternation_with_anchor_after(self):
        r = Regex.get_parse_tree(r"(a|ab)\b")
        print("\n".join(fmttree(r)))
        errs = []
        check_prefix_ordering(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_out_of_order_crazy_complicated(self):
        r = Regex.get_parse_tree(r"""(!=|#|&&|&|\(|\)|\*|\+|,|-|-\.)""")
        # |->|\.|\.\.|::|:=|:>|:|;;|;|<|<-|=|>|>]|>}|\?|\?\?|\[|\[<|\[>|\[\||]|_|`|{|{<|\||\|]|}|~)''')
        print("\n".join(fmttree(r)))
        errs = []
        check_prefix_ordering(r, errs)
        self.assertEqual(len(errs), 1)

    def test_good_charclass(self):
        r = Regex.get_parse_tree(r"[a-zA-Z]")
        print("\n".join(fmttree(r)))
        errs = []
        check_charclass_homogeneous_ranges(r, errs)
        self.assertEqual(len(errs), 0)

    def test_good_charclass_hex(self):
        r = Regex.get_parse_tree(r"[\x00-\xff]")
        print("\n".join(fmttree(r)))
        errs = []
        check_charclass_homogeneous_ranges(r, errs)
        self.assertEqual(len(errs), 0)

    def test_bad_charclass(self):
        r = Regex.get_parse_tree(r"[A-z]")
        print("\n".join(fmttree(r)))
        print(r.children[0].chars)
        errs = []
        check_charclass_homogeneous_ranges(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)

    # Now that we run the regex through sre_parse, this is invalid.
    # def test_bad_charclass2(self):
    #    r = Regex.get_parse_tree(r'[z-A]')
    #    print('\n'.join(fmttree(r)))
    #    print(r.children[0].chars)
    #    errs = []
    #    check_charclass_homogeneous_ranges(r, errs)
    #    print(errs)
    #    self.assertEqual(len(errs), 2)

    def test_bad_charclass3(self):
        r = Regex.get_parse_tree(r"[\010-\020]")
        print("\n".join(fmttree(r)))
        print(r.children[0].chars)
        errs = []
        check_charclass_homogeneous_ranges(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_good_unicode_charclass(self):
        r = Regex.get_parse_tree("[\u1000-\uffff]")
        print("\n".join(fmttree(r)))
        print(r.children[0].chars)
        errs = []
        check_charclass_homogeneous_ranges(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_dash_begins_charclass(self):
        r = Regex.get_parse_tree(r"[-_]")
        print("\n".join(fmttree(r)))
        print(r.children[0].chars)
        errs = []
        check_charclass_homogeneous_ranges(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)
        self.assertEqual(len(r.children[0].chars), 2)
        self.assertEqual(r.children[0].chars[0].data, "-")
        self.assertEqual(r.children[0].chars[1].data, "_")

    def test_dash_ends_charclass(self):
        r = Regex.get_parse_tree(r"[_-]")
        print("\n".join(fmttree(r)))
        print(r.children[0].chars)
        errs = []
        check_charclass_homogeneous_ranges(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)
        self.assertEqual(len(r.children[0].chars), 2)
        self.assertEqual(r.children[0].chars[0].data, "_")
        self.assertEqual(r.children[0].chars[1].data, "-")

    def test_dash_after_range_charclass(self):
        r = Regex.get_parse_tree(r"[0-9-_]")
        print("\n".join(fmttree(r)))
        print(r.children[0].chars)
        errs = []
        check_charclass_homogeneous_ranges(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)
        self.assertEqual(len(r.children[0].chars), 3)
        self.assertEqual(r.children[0].chars[0].a.data, "0")
        self.assertEqual(r.children[0].chars[0].b.data, "9")
        self.assertEqual(r.children[0].chars[1].data, "-")
        self.assertEqual(r.children[0].chars[2].data, "_")

    def test_python_named_capture_groups(self):
        r = Regex.get_parse_tree(r"(?P<name>x)")
        print("\n".join(fmttree(r)))
        errs = []
        bygroups_check_no_python_named_capture_groups(r, errs, (Text,))
        self.assertEqual(len(errs), 1)

    def test_no_python_named_capture_groups(self):
        r = Regex.get_parse_tree(r"(x)")
        print("\n".join(fmttree(r)))
        errs = []
        bygroups_check_no_python_named_capture_groups(r, errs, (Text,))
        self.assertEqual(len(errs), 0)

    def test_run_all_checkers_no_errors(self):
        r = Regex.get_parse_tree(r"x")
        print("\n".join(fmttree(r)))
        errs = run_all_checkers(r)
        self.assertEqual(len(errs), 0)

    def test_run_all_checkers_errors(self):
        r = Regex.get_parse_tree(r"(?P<name>x|)")
        print("\n".join(fmttree(r)))
        errs = run_all_checkers(r, (Text,))
        self.assertEqual(len(errs), 3)

    def test_run_all_checkers_curly_ok(self):
        r = Regex.get_parse_tree(r"\{")
        print("\n".join(fmttree(r)))
        errs = run_all_checkers(r)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_run_all_checkers_curly(self):
        r = Regex.get_parse_tree(r"{")
        print("\n".join(fmttree(r)))
        errs = run_all_checkers(r)
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_bygroups_check_overlap_success(self):
        r = Regex.get_parse_tree(r"(a)?(b)")
        print("\n".join(fmttree(r)))
        errs = []
        bygroups_check_overlap(r, errs, (Text, Text))
        self.assertEqual(len(errs), 0)

    def test_bygroups_check_overlap_fail(self):
        r = Regex.get_parse_tree(r"z(a)?z(b)z")
        print("\n".join(fmttree(r)))
        errs = []
        bygroups_check_overlap(r, errs, (Text, Text))
        print(errs)
        self.assertEqual(len(errs), 3)
        # 0 5 9

    def test_bygroups_check_overlap_fail2(self):
        r = Regex.get_parse_tree(r"\b(a)$")
        print("\n".join(fmttree(r)))
        errs = []
        bygroups_check_overlap(r, errs, (Text,))
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_bygroups_check_overlap_nested_length(self):
        r = Regex.get_parse_tree(r"\b(a)((b)c)$")
        print("\n".join(fmttree(r)))
        errs = []
        bygroups_check_overlap(r, errs, (Text, Text))
        print(errs)
        self.assertEqual(len(errs), 1)
        self.assertEqual(errs[0][1], logging.INFO)

    def test_bygroups_check_overlap_nested_length2(self):
        r = Regex.get_parse_tree(r"\b(a)((b)c)$")
        print("\n".join(fmttree(r)))
        errs = []
        bygroups_check_overlap(r, errs, (Text, Text, Text))
        print(errs)
        self.assertEqual(len(errs), 1)
        self.assertEqual(errs[0][1], logging.ERROR)

    def test_bygroups_check_overlap_lookaround_ok(self):
        r = Regex.get_parse_tree(r"(?<!\.)(Class|Structure|Enum)(\s+)")
        print("\n".join(fmttree(r)))
        errs = []
        bygroups_check_overlap(r, errs, (Text, Text))
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_bygroups_check_overlap_descending(self):
        r = Regex.get_parse_tree(r"(?:^|\b)(foo)")
        print("\n".join(fmttree(r)))
        errs = []
        bygroups_check_overlap(r, errs, (Text,))
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_bygroups_check_overlap_descending2(self):
        r = Regex.get_parse_tree(r"(?:^|xx)(foo)")
        print("\n".join(fmttree(r)))
        errs = []
        bygroups_check_overlap(r, errs, (Text,))
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_bygroups_check_overlap_descending_with_capture(self):
        r = Regex.get_parse_tree(
            r"(?:([A-Za-z_][A-Za-z0-9_]*)(\.))?([A-Za-z_][A-Za-z0-9_]*)"
        )
        print("\n".join(fmttree(r)))
        errs = []
        bygroups_check_overlap(r, errs, (Text, Text, Text))
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_bygroups_check_overlap_descending_with_capture_and_gap(self):
        r = Regex.get_parse_tree(
            r"(?:([A-Za-z_][A-Za-z0-9_]*)x(\.))?([A-Za-z_][A-Za-z0-9_]*)"
        )
        print("\n".join(fmttree(r)))
        errs = []
        bygroups_check_overlap(r, errs, (Text, Text, Text))
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_bygroups_check_overlap_but_none_for_token(self):
        r = Regex.get_parse_tree(r"(<(%)?)(\w+)((?(2)%)>)")
        print("\n".join(fmttree(r)))
        errs = []
        bygroups_check_overlap(r, errs, (Punctuation, None, Name, Punctuation))
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_capture_group_in_repetition(self):
        r = Regex.get_parse_tree(r"(a)+((b)|c)*")
        print("\n".join(fmttree(r)))
        errs = []
        bygroups_check_no_capture_group_in_repetition(r, errs, (Text, Text))
        print(errs)
        self.assertEqual(len(errs), 3)

    def test_no_capture_group_in_repetition(self):
        # '?' is special-cased as being an okay repetition.
        r = Regex.get_parse_tree(r"(a)?(b)")
        print("\n".join(fmttree(r)))
        errs = []
        bygroups_check_no_capture_group_in_repetition(r, errs, (Text, Text))
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_no_bels(self):
        r = Regex.get_parse_tree("a\bb")
        errs = []
        check_no_bels(r, errs)
        self.assertEqual(len(errs), 1)

    def test_consecutive_dots(self):
        r = Regex.get_parse_tree("a...")
        errs = []
        check_no_consecutive_dots(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)
        self.assertEqual(("111", logging.WARNING, 1), errs[0][:3])

    def test_toknum_good(self):
        r = Regex.get_parse_tree("(a)(b)")
        errs = []
        bygroups_check_toknum(r, errs, (Text, Text))
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_toknum_too_few(self):
        r = Regex.get_parse_tree("(a)")
        errs = []
        bygroups_check_toknum(r, errs, (Text, Text))
        print(errs)
        self.assertEqual(len(errs), 1)
        self.assertEqual(("107", logging.ERROR, 0), errs[0][:3])

    def test_toknum_too_many(self):
        r = Regex.get_parse_tree("((a)b)")
        errs = []
        bygroups_check_toknum(r, errs, (Text,))
        print(errs)
        self.assertEqual(len(errs), 1)
        self.assertEqual(("107", logging.INFO, 0), errs[0][:3])

    def test_superfluous_capture_single_token(self):
        # A single-token action does not consume any group, so the parens are
        # superfluous. https://github.com/pygments/pygments/pull/3232
        r = Regex.get_parse_tree(r"(shared|temp|local)")
        errs = []
        groups_check_superfluous_capture(r, errs, None)
        print(errs)
        self.assertEqual(len(errs), 1)
        self.assertEqual(("129", logging.WARNING, 0), errs[0][:3])

    def test_nested_quantifier_redos_plus_plus(self):
        r = Regex.get_parse_tree(r"(a+)+b")
        errs = []
        check_nested_quantifier_redos(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)
        self.assertEqual(("130", logging.WARNING, 0), errs[0][:3])

    def test_nested_quantifier_redos_nothing_follows(self):
        # The engine stops at the first way of matching a loop that ends the
        # regex, so it cannot backtrack into it.
        for pat in (
            r"x(?:(a+|b)+)",
            r"(a+|b)*",
            r"(\d+|#|\w+)+",
            r"(?=(a+|b)+)c",
            r"(?:x(a+|b)+)*",
            r"(?:x(a+|b)+){1,3}",
        ):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_nested_quantifier_redos(r, errs)
            self.assertEqual(errs, [], pat)

    def test_nested_quantifier_redundant_when_nothing_follows(self):
        # Nothing to backtrack for, but a group that only repeats a repetition
        # is still a single quantifier written twice.
        for pat in (
            r"(a+)+",
            r"(?:(a+))+",
            r"(?:a|(b+)+)",
            r"((a+)+|c)+",
            r"(?=(a+)+)b",
            r"(?!(a+)+)b",
            r"(?<=(a+)+)b",
        ):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_nested_quantifier_redos(r, errs)
            self.assertEqual(len(errs), 1, pat)
            self.assertEqual("130", errs[0][0], pat)
            self.assertIn("Redundant nested quantifier", errs[0][3], pat)

    def test_nested_quantifier_redos_something_follows(self):
        for pat in (
            r"(a+)+b",
            r"(a+)+$",
            r"(a+)+(?=b)",
            r"(?=(a+)+b)c",
            r"(?:(a+)+|c)d",
            r"((a+)+b)+",
            # The second iteration has to match after the first one.
            r"(x(a+)+){2}",
            r"(x(a+)+){2,}",
        ):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_nested_quantifier_redos(r, errs)
            self.assertEqual(len(errs), 1, pat)
            self.assertEqual("130", errs[0][0], pat)

    def test_superfluous_capture_grouping_still_flagged(self):
        # Even when the group is needed for precedence, it should be
        # non-capturing under a single-token action.
        r = Regex.get_parse_tree(r"(Right|Left) Join")
        errs = []
        groups_check_superfluous_capture(r, errs, None)
        print(errs)
        self.assertEqual(len(errs), 1)
        self.assertEqual(("129", logging.WARNING, 0), errs[0][:3])

    def test_superfluous_capture_multiple(self):
        r = Regex.get_parse_tree(r"(a)(b)")
        errs = []
        groups_check_superfluous_capture(r, errs, None)
        print(errs)
        self.assertEqual(len(errs), 2)

    def test_superfluous_capture_ok_with_bygroups(self):
        # bygroups() consumes the captured text, so the group is required.
        r = Regex.get_parse_tree(r"(shared|temp|local)")
        errs = []
        groups_check_superfluous_capture(r, errs, (Text,))
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_superfluous_capture_ok_with_backref(self):
        # A backreference relies on the group numbering.
        r = Regex.get_parse_tree(r"(['\"]).*?\1")
        errs = []
        groups_check_superfluous_capture(r, errs, None)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_superfluous_capture_ok_non_capturing(self):
        r = Regex.get_parse_tree(r"(?:shared|temp|local)")
        errs = []
        groups_check_superfluous_capture(r, errs, None)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_nested_quantifier_redos_star_variants(self):
        for pat in (r"(a+)*b", r"(?:a+)*b", r"([ab]*)+c", r"(a{1,})+b", r"(.*)+b"):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_nested_quantifier_redos(r, errs)
            print(pat, errs)
            self.assertEqual(len(errs), 1, pat)
            self.assertEqual("130", errs[0][0], pat)

    def test_nested_quantifier_redos_alternation_branch(self):
        r = Regex.get_parse_tree(r"(a+|b)*c")
        errs = []
        check_nested_quantifier_redos(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)
        self.assertEqual("130", errs[0][0])

    def test_nested_quantifier_redos_nested_group(self):
        r = Regex.get_parse_tree(r"(?:(a+))+b")
        errs = []
        check_nested_quantifier_redos(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_nested_quantifier_redos_ok_anchored_body(self):
        # A mandatory fixed part delimits successive iterations: not ambiguous.
        for pat in (r"(ab+)+", r"(a+b)+", r"(a|b)+", r"a+", r"(a+)?", r"(a+){2}"):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_nested_quantifier_redos(r, errs)
            print(pat, errs)
            self.assertEqual(len(errs), 0, pat)

    def test_nested_quantifier_redos_ok_common_string_body(self):
        # Ubiquitous string-lexer idioms must not be flagged.
        for pat in (r'(\.|[^"])*', r'([^"\\]|\\.)*'):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_nested_quantifier_redos(r, errs)
            print(pat, errs)
            self.assertEqual(len(errs), 0, pat)

    def test_single_char_alternation_literals(self):
        r = Regex.get_parse_tree(r"a|b|c")
        errs = []
        check_single_char_alternation(r, errs)
        self.assertEqual(len(errs), 1)
        self.assertEqual("131", errs[0][0])
        self.assertIn("[abc]", errs[0][3])

    def test_single_char_alternation_with_builtin_and_escapes(self):
        r = Regex.get_parse_tree(r"\d|_|\.")
        errs = []
        check_single_char_alternation(r, errs)
        self.assertEqual(len(errs), 1)
        # The '.' escape is redundant inside a class and is dropped.
        self.assertIn(r"[\d_.]", errs[0][3])

    def test_single_char_alternation_minimizes_redundant_escapes(self):
        # Metacharacters that are literal inside a class lose their backslash,
        # but ']' and '^' must stay escaped so the class is not broken.
        r = Regex.get_parse_tree(r"\.|\+|\(|\||\]|\^")
        errs = []
        check_single_char_alternation(r, errs)
        self.assertEqual(len(errs), 1)
        self.assertIn(r"[.+(|\]\^]", errs[0][3])

    def test_single_char_alternation_unneeded_escapes(self):
        # The parser types escapes of characters that need none as Suspicious;
        # they fold into the class without their backslash, except for the ones
        # that mean something inside a class.
        r = Regex.get_parse_tree(r"\[|\]|\(|\)|,|\:|\&")
        errs = []
        check_single_char_alternation(r, errs)
        self.assertEqual(len(errs), 1)
        self.assertIn(r"[\[\](),:&]", errs[0][3])
        r = Regex.get_parse_tree(r"\:|\-")
        errs = []
        check_single_char_alternation(r, errs)
        self.assertEqual(len(errs), 1)
        self.assertIn(r"[:\-]", errs[0][3])

    def test_single_char_alternation_ignores_letter_escapes(self):
        # \a is a bell, not an unneeded escape of "a".
        r = Regex.get_parse_tree(r"\a|b")
        errs = []
        check_single_char_alternation(r, errs)
        self.assertEqual(errs, [])

    def _unnecessary_escapes(self, pattern, flags=0):
        errs = []
        check_unnecessary_escape(Regex.get_parse_tree(pattern, flags), errs)
        return errs

    def test_unnecessary_escape_flagged(self):
        for pat in (r"a\:b", r"x\/y", r"[\:a]", r"\;", r"\!\%\<\>\,\="):
            errs = self._unnecessary_escapes(pat)
            self.assertGreaterEqual(len(errs), 1, pat)
            self.assertEqual({("134", logging.WARNING)}, {e[:2] for e in errs}, pat)
        # Characters that matter in some contexts get their own message id.
        for pat in (r"a\&", r"a\-b", r"a\~", r"a\ b", r"a\#"):
            errs = self._unnecessary_escapes(pat)
            self.assertEqual(len(errs), 1, pat)
            self.assertEqual(("135", logging.WARNING), errs[0][:2], pat)
        errs = self._unnecessary_escapes(r"x\/y\&")
        self.assertEqual([1, 4], [e[2] for e in errs])
        self.assertIn(r"\/", errs[0][3])

    def test_unnecessary_escape_needed_or_unrelated(self):
        for pat in (
            r"\.\(\)\[\]\{\}\|\*\+\?\^\$\\",  # metacharacters
            r"[\-a]",  # the dash in a class
            r"\r\n\t\a\v\f\0",  # real escapes
            r"\'\"",  # needed for the Python string, not the regex
            r"\d\w\s\b",
        ):
            self.assertEqual(self._unnecessary_escapes(pat), [], pat)

    def test_unnecessary_escape_verbose(self):
        # Whitespace and # are only literal in verbose mode when escaped.
        self.assertEqual(self._unnecessary_escapes(r"a\ b\#c", re.VERBOSE), [])
        self.assertEqual(self._unnecessary_escapes(r"(?x)a\ b\#c"), [])
        self.assertEqual(len(self._unnecessary_escapes(r"a\ b\#c")), 2)
        # Other escapes are still unnecessary in verbose mode.
        self.assertEqual(len(self._unnecessary_escapes(r"a\:b", re.VERBOSE)), 1)

    def test_single_char_alternation_nested_in_group(self):
        r = Regex.get_parse_tree(r"(a|b)c")
        errs = []
        check_single_char_alternation(r, errs)
        self.assertEqual(len(errs), 1)
        self.assertIn("[ab]", errs[0][3])

    def test_single_char_alternation_ignores_multichar(self):
        for pat in (r"foo|bar", r"a|bc", r"ab|c"):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_single_char_alternation(r, errs)
            self.assertEqual(len(errs), 0, pat)

    def test_single_char_alternation_ignores_non_literal_atoms(self):
        # '.' changes meaning inside a class; anchors/groups/repeats aren't
        # single characters, and ']'/'-'/'^' would break or alter the class.
        for pat in (r"a|.", r"a|b+", r"a|^", r"a|(bc)", r"a|]", r"1|-|9", r"a|^|b"):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_single_char_alternation(r, errs)
            self.assertEqual(len(errs), 0, pat)

    def test_quantified_lookaround_variants(self):
        for pat in (r"(?=a)+", r"(?=a)*", r"(?=a)?", r"(?!a)*", r"(?<=a)+", r"(?<!a)?"):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_quantified_lookaround(r, errs)
            self.assertEqual(len(errs), 1, pat)
            self.assertEqual("132", errs[0][0], pat)
            self.assertEqual(logging.WARNING, errs[0][1], pat)

    def test_quantified_lookaround_redundant_vs_disabling(self):
        # +, {n} and {n,} (n>=1) keep the assertion: merely redundant.
        for pat in (r"(?=a)+", r"(?=a){2}", r"(?=a){1,3}", r"(?<=a){2,}"):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_quantified_lookaround(r, errs)
            self.assertEqual(len(errs), 1, pat)
            self.assertIn("Redundant", errs[0][3], pat)
        # *, ? and {0,m} allow zero iterations: they disable the assertion.
        for pat in (r"(?=a)*", r"(?=a)?", r"(?!a){0,3}"):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_quantified_lookaround(r, errs)
            self.assertEqual(len(errs), 1, pat)
            self.assertIn("disabling it", errs[0][3], pat)

    def test_quantified_lookaround_in_context(self):
        r = Regex.get_parse_tree(r"a(?=b)+c")
        errs = []
        check_quantified_lookaround(r, errs)
        self.assertEqual(len(errs), 1)

    def test_quantified_lookaround_ok_unquantified(self):
        for pat in (r"(?=a)b", r"(?:a)+", r"(a)+", r"a+"):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_quantified_lookaround(r, errs)
            self.assertEqual(len(errs), 0, pat)

    def test_redundant_noncapturing_group_single_atom(self):
        for pat in (
            r"(?:a)",
            r"(?:a)+",
            r"(?:\d)*",
            r"(?:[abc])+",
            r"(?:(x))",
            r"(?:a){2}",
        ):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_redundant_noncapturing_group(r, errs)
            self.assertEqual(len(errs), 1, pat)
            self.assertEqual("133", errs[0][0], pat)

    def test_redundant_noncapturing_group_concatenation(self):
        for pat in (r"(?:ab)", r"x(?:ab)y", r"(?:a+)", r"x(?:a+)y"):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_redundant_noncapturing_group(r, errs)
            self.assertEqual(len(errs), 1, pat)

    def test_redundant_noncapturing_group_whole_pattern_alternation(self):
        for pat in (r"(?:a|b)", r"(?:abc|def)", r"(?:a)|b"):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_redundant_noncapturing_group(r, errs)
            self.assertEqual(len(errs), 1, pat)

    def test_redundant_noncapturing_group_needed(self):
        # The group is load-bearing and must not be flagged.
        for pat in (r"(?:ab)+", r"(?:a|b)+", r"(?:a+)+", r"x(?:a|b)y", r"(?:a|b)c"):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_redundant_noncapturing_group(r, errs)
            self.assertEqual(len(errs), 0, pat)

    def test_redundant_noncapturing_group_quantified_anchor(self):
        # Removing the group would leave an illegal quantified anchor (^+).
        for pat in (r"(?:^)+", r"(?:\b)*", r"(?:$)+"):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_redundant_noncapturing_group(r, errs)
            self.assertEqual(len(errs), 0, pat)

    def test_unnecessary_i_flag(self):
        r = Regex.get_parse_tree(r"(?i).")
        errs = []
        check_bad_flags(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)
        self.assertEqual(("113", logging.WARNING, 0), errs[0][:3])

    def test_necessary_i_flag(self):
        r = Regex.get_parse_tree(r"(?i)(a|b)")
        errs = []
        check_bad_flags(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_necessary_i_flag_in_alternation1(self):
        r = Regex.get_parse_tree(r"(?i)[a-c]")
        errs = []
        check_bad_flags(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_necessary_i_flag_in_alternation2(self):
        r = Regex.get_parse_tree(r"(?i)[a]")
        errs = []
        check_bad_flags(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_necessary_i_flag_in_alternation3(self):
        r = Regex.get_parse_tree(r"(?i)[\x00-\x67]")
        errs = []
        check_bad_flags(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_unnecessary_m_flag(self):
        r = Regex.get_parse_tree(r"(?m).")
        errs = []
        check_bad_flags(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)
        self.assertEqual(("113", logging.WARNING, 0), errs[0][:3])

    def test_necessary_i_flag2(self):
        r = Regex.get_parse_tree(r"(?m).$")
        errs = []
        check_bad_flags(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_unnecessary_x_flag(self):
        r = Regex.get_parse_tree(r"(?x)foo[ ]")
        errs = []
        check_bad_flags(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_necessary_x_flag(self):
        r = Regex.get_parse_tree(r"(?x)foo ")
        errs = []
        check_bad_flags(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_necessary_x_flag_2(self):
        r = Regex.get_parse_tree(r"(?x)foo#comment")
        errs = []
        check_bad_flags(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_suspicious_anchors_ok(self):
        r = Regex.get_parse_tree(r"^(a|b)$")
        errs = []
        check_suspicious_anchors(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_suspicious_anchors(self):
        r = Regex.get_parse_tree(r"^a|b$")
        errs = []
        check_suspicious_anchors(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_suspicious_anchors_anchor_only_branch_ok(self):
        r = Regex.get_parse_tree(r"(^foo$|\Z)")
        errs = []
        check_suspicious_anchors(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_suspicious_anchors_anchor_only_branch_elsewhere(self):
        # An anchor-only branch must not hide a real `^a|b$` in another alternation.
        r = Regex.get_parse_tree(r"(^a|b$)|\Z")
        errs = []
        check_suspicious_anchors(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_suspicious_whole_string_anchors(self):
        r = Regex.get_parse_tree(r"\Aa|b|c\Z")
        errs = []
        check_suspicious_anchors(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_single_charclass_ok(self):
        r = Regex.get_parse_tree(r"[a-c]")
        errs = []
        check_single_character_classes(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_single_charclass_bad(self):
        r = Regex.get_parse_tree(r"[a-a]")
        errs = []
        check_single_character_classes(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_single_charclass_bad2(self):
        r = Regex.get_parse_tree(r"[ ]")
        errs = []
        check_single_character_classes(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_single_charclass_ok_if_repeated(self):
        r = Regex.get_parse_tree(r"[ ]?")
        errs = []
        check_single_character_classes(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_charclass_overlap(self):
        r = Regex.get_parse_tree(r"[\d\d]")
        errs = []
        check_charclass_overlap(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_charclass_overlap2(self):
        r = Regex.get_parse_tree(r"[\d1]")
        errs = []
        check_charclass_overlap(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_charclass_overlap3(self):
        r = Regex.get_parse_tree(r"[\dx]")
        errs = []
        check_charclass_overlap(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_charclass_overlap4(self):
        r = Regex.get_parse_tree(r"[\Sx]")
        errs = []
        check_charclass_overlap(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_single_entry_charclass(self):
        r = Regex.get_parse_tree(r"[0]")
        errs = []
        check_charclass_len(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)
        self.assertEqual(logging.WARNING, errs[0][1])

    def test_single_entry_charclass_ok(self):
        r = Regex.get_parse_tree(r"[ ]")
        errs = []
        check_charclass_len(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)
        self.assertEqual(logging.INFO, errs[0][1])

    def test_single_entry_optional_charclass(self):
        r = Regex.get_parse_tree(r"0[0]?")
        errs = []
        check_charclass_len(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)
        self.assertEqual(logging.INFO, errs[0][1])

    def test_single_entry_charclass_doesnt_fire_when_negated(self):
        r = Regex.get_parse_tree(r"[^0]")
        errs = []
        check_charclass_len(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_single_entry_charclass_doesnt_fire_on_ranges(self):
        r = Regex.get_parse_tree(r"[a-b]")
        errs = []
        check_charclass_len(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_single_entry_charclass_ok2(self):
        r = Regex.get_parse_tree(r"[#]", re.VERBOSE)
        errs = []
        check_charclass_len(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)
        self.assertEqual(logging.WARNING, errs[0][1])
        self.assertTrue("backslash" in errs[0][3])

    def test_negated_charclass_with_builtin_range(self):
        r = Regex.get_parse_tree(r"[^\s]")
        errs = []
        check_charclass_negation(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_negated_charclass_with_multiple_builtin_range(self):
        r = Regex.get_parse_tree(r"[^\s\D]")
        errs = []
        check_charclass_negation(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_negated_charclass_with_builtin_range2(self):
        r = Regex.get_parse_tree(r"[\s]")
        errs = []
        check_charclass_negation(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_negated_charclass_only_bracket(self):
        r = Regex.get_parse_tree(r"[^]]+")
        errs = []
        check_charclass_negation(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_charclass_case_insensitive_overlap_ok(self):
        r = Regex.get_parse_tree(r"(?i)[a-f]")
        errs = []
        check_charclass_case_insensitive_overlap(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_charclass_case_insensitive_overlap_ok2(self):
        # TODO, catch this too, but suppress if not related to case-folding,
        # e.g. a-fa-z should trigger some other error, not this one, but
        # (?i)a-fA-Z should trigger this one.
        r = Regex.get_parse_tree(r"(?i)[a-fA-Z]")
        errs = []
        check_charclass_case_insensitive_overlap(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_charclass_case_insensitive_overlap_flag(self):
        r = Regex.get_parse_tree(r"[0-9a-fA-F]", flags=re.I)
        errs = []
        check_charclass_case_insensitive_overlap(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_charclass_case_insensitive_overlap_directive(self):
        r = Regex.get_parse_tree(r"(?i)[0-9a-fA-F]")
        errs = []
        check_charclass_case_insensitive_overlap(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_charclass_case_insensitive_resets_properly(self):
        r = Regex.get_parse_tree(r"(?i)[a-f][a-f]")
        errs = []
        check_charclass_case_insensitive_overlap(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_caret_in_multiline(self):
        r = Regex.get_parse_tree(r"^\s+", re.M)
        errs = []
        check_multiline_anchors(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_caret_without_multiline(self):
        r = Regex.get_parse_tree(r"^\s+", 0)
        errs = []
        check_multiline_anchors(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)

    # Disabled \d optimization right now.
    # def test_charclass_simplify(self):
    #    r = Regex.get_parse_tree(r'[0-9_]', 0)
    #    errs = []
    #    check_charclass_simplify(r, errs)
    #    print(errs)
    #    self.assertEqual(len(errs), 1)
    #    self.assertTrue('[0-9_]' in errs[0][-1])
    #    self.assertTrue('[\\d_]' in errs[0][-1])

    def test_charclass_simplify_escaped_parenthesis(self):
        r = Regex.get_parse_tree(r"[\(]", re.A)
        errs = []
        check_charclass_simplify(r, errs)
        self.assertEqual(
            errs,
            [
                (
                    "123",
                    logging.WARNING,
                    0,
                    r"Regex can be written more simply: [\(] -> \(",
                )
            ],
        )

    def test_charclass_simplify_unescaped_parenthesis(self):
        r = Regex.get_parse_tree("[(]", re.A)
        errs = []
        check_charclass_simplify(r, errs)
        self.assertEqual(
            errs,
            [
                (
                    "123",
                    logging.WARNING,
                    0,
                    r"Regex can be written more simply: [(] -> \(",
                )
            ],
        )

    def test_charclass_simplify_no_longer_literal(self):
        # Escaping this raw character outside the class would be longer.
        r = Regex.get_parse_tree("[\x80]", re.A)
        errs = []
        check_charclass_simplify(r, errs)
        self.assertEqual(errs, [])

    def test_charclass_simplify_literal_preserves_matches(self):
        literals = "()[]{}.*+?^$|\\ #a0-'\t\n\r"
        for flags in (re.A, re.A | re.I, re.A | re.X, re.A | re.I | re.X):
            for literal in literals:
                with self.subTest(literal=repr(literal), flags=flags):
                    # Hex escapes make every class eligible for simplification.
                    pattern = r"[\x%02x]" % ord(literal)
                    r = Regex.get_parse_tree(pattern, flags)
                    errs = []
                    check_charclass_simplify(r, errs)
                    self.assertEqual(len(errs), 1)
                    replacement = errs[0][3].split(" -> ", 1)[1]
                    original = re.compile(pattern, flags)
                    simplified = re.compile(replacement, flags)
                    self.assertIsNotNone(simplified.fullmatch(literal))
                    samples = ["", literal * 2] + [chr(i) for i in range(256)]
                    for sample in samples:
                        self.assertEqual(
                            bool(original.fullmatch(sample)),
                            bool(simplified.fullmatch(sample)),
                            repr(sample),
                        )

    def test_charclass_simplify_literal_preserves_context(self):
        pattern = r"a[\x7b]2}b"
        errs = []
        check_charclass_simplify(Regex.get_parse_tree(pattern, re.A), errs)
        self.assertEqual(len(errs), 1)
        replacement = errs[0][3].split(" -> ", 1)[1]
        simplified = re.compile(pattern.replace(r"[\x7b]", replacement), re.A)
        self.assertIsNotNone(simplified.fullmatch("a{2}b"))
        self.assertIsNone(simplified.fullmatch("aab"))

    def test_charclass_simplify_suggest_range(self):
        # Need to use ASCII mode to enable this checker.
        r = Regex.get_parse_tree(r"[01acb234]", re.A)
        errs = []
        check_charclass_simplify(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)
        self.assertTrue("0-4a-c" in errs[0][3], errs[0][3])

    def test_charclass_simplify_insensitive1(self):
        r = Regex.get_parse_tree(r"[a-z0-9_]", re.I | re.A)
        errs = []
        check_charclass_simplify(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)
        self.assertTrue("\\w" in errs[0][3], errs[0][3])

    def test_charclass_simplify_insensitive2(self):
        r = Regex.get_parse_tree(r"[A-Z0-9_]", re.I | re.A)
        errs = []
        check_charclass_simplify(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)
        self.assertTrue("\\w" in errs[0][3], errs[0][3])

    def test_charclass_simplify_insensitive3(self):
        r = Regex.get_parse_tree(r"[eE]", re.I | re.A)
        errs = []
        check_charclass_simplify(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)
        self.assertTrue("-> e" in errs[0][3], errs[0][3])

    def test_charclass_simplify_noop(self):
        r = Regex.get_parse_tree(r"[\d_]", 0)
        errs = []
        check_charclass_simplify(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_unescaped_curly_brace(self):
        r = Regex.get_parse_tree(r"{", 0)
        errs = []
        check_unescaped_braces(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_redundant_repetition(self):
        r = Regex.get_parse_tree(r"a{1}", 0)
        errs = []
        check_redundant_repetition(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_redundant_repetition_ok(self):
        r = Regex.get_parse_tree(r"a{1,4}", 0)
        errs = []
        check_redundant_repetition(r, errs)
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_redundant_repetition_star(self):
        r = Regex.get_parse_tree(r"a{0,1}", 0)
        errs = []
        check_redundant_repetition(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_redundant_whitespace_alternation(self):
        for pat in (r"(\n|\s+)+", r"(\n|\s)+", r"(\s|\n)+", r"(\s|\n)*"):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_redundant_whitespace_alternation(r, errs)
            print(pat, errs)
            self.assertEqual(len(errs), 1, pat)

    def test_redundant_whitespace_alternation_noncapturing(self):
        r = Regex.get_parse_tree(r"(?:\n|\s)+")
        errs = []
        check_redundant_whitespace_alternation(r, errs)
        self.assertEqual(len(errs), 1)

    def test_redundant_whitespace_alternation_ok(self):
        # No \s branch, a non-whitespace branch, or no outer +/* repetition.
        for pat in (r"(\n|\t)+", r"(\d|\s)+", r"(\n|\s)?", r"(\n|\s)", r"\s+"):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_redundant_whitespace_alternation(r, errs)
            print(pat, errs)
            self.assertEqual(len(errs), 0, pat)

    def test_dot_newline_alternation(self):
        for pat in (r"(.|\n)*?", r"(.|\n)", r".|\n", r"(\n|.)+", r"(.|\n|\r)*?"):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_dot_newline_alternation(r, errs)
            print(pat, errs)
            self.assertEqual(len(errs), 1, pat)

    def test_dot_newline_alternation_ok(self):
        # No \n branch, no . branch, or a multi-character branch.
        for pat in (r"(.|a)+", r"(\n|a)+", r"(a|b)+", r"(.|\n|foo)+", r"[\s\S]*?"):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_dot_newline_alternation(r, errs)
            print(pat, errs)
            self.assertEqual(len(errs), 0, pat)

    def test_redundant_lookaround(self):
        for pat in (r"(?<=\b)", r"(?=\b)", r"(?!\b)", r"(?<!\b)", r"(?<=^)", r"(?=$)"):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_redundant_lookaround(r, errs)
            print(pat, errs)
            self.assertEqual(len(errs), 1, pat)

    def test_redundant_lookaround_string_anchors(self):
        for pat in (r"(?=\A)", r"(?=\Z)", r"(?<=\A)", r"(?<=\Z)"):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_redundant_lookaround(r, errs)
            print(pat, errs)
            self.assertEqual(len(errs), 1, pat)

    def test_redundant_lookaround_embedded(self):
        # The lookaround is only part of a larger pattern.
        r = Regex.get_parse_tree(r"foo(?=\b)bar")
        errs = []
        check_redundant_lookaround(r, errs)
        print(errs)
        self.assertEqual(len(errs), 1)
        # Reported at the position of the offending group.
        self.assertEqual(errs[0][2], 3)

    def test_redundant_lookaround_multiple(self):
        r = Regex.get_parse_tree(r"(?=\b)x(?<=^)y(?!\b)")
        errs = []
        check_redundant_lookaround(r, errs)
        print(errs)
        self.assertEqual(len(errs), 3)

    def test_redundant_lookaround_message(self):
        r = Regex.get_parse_tree(r"(?=\b)")
        errs = []
        check_redundant_lookaround(r, errs)
        self.assertEqual(len(errs), 1)
        self.assertIn(r"\b", errs[0][3])
        # Negative lookaround over \b suggests \B.
        errs = []
        check_redundant_lookaround(Regex.get_parse_tree(r"(?!\b)"), errs)
        self.assertEqual(len(errs), 1)
        self.assertIn(r"\B", errs[0][3])

    def test_redundant_lookaround_ok(self):
        # Lookarounds over more than a bare assertion, or negative lookarounds
        # over anchors with no named negation.
        for pat in (r"(?=\bx)", r"(?<=abc)", r"(?!foo)", r"(?<==)", r"(?!^)"):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_redundant_lookaround(r, errs)
            print(pat, errs)
            self.assertEqual(len(errs), 0, pat)

    def test_redundant_lookaround_ok_negative_anchors(self):
        # Negative lookarounds over anchors other than \b have no named
        # replacement, so they must not be flagged.
        for pat in (r"(?!$)", r"(?<!^)", r"(?!\A)", r"(?<!\Z)"):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_redundant_lookaround(r, errs)
            print(pat, errs)
            self.assertEqual(len(errs), 0, pat)

    def test_redundant_lookaround_ok_plain_group(self):
        # Ordinary (capturing / non-capturing) groups are never lookarounds.
        for pat in (r"(\b)", r"(?:\b)", r"(^)", r"(?:$)"):
            r = Regex.get_parse_tree(pat)
            errs = []
            check_redundant_lookaround(r, errs)
            print(pat, errs)
            self.assertEqual(len(errs), 0, pat)

    def test_manual_empty_string(self):
        r = Regex.get_parse_tree("")
        errs = []
        manual_check_for_empty_string_match(r, errs, ("", Token))
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_manual_empty_string_after_word(self):
        r = Regex.get_parse_tree(r"$\b")
        errs = []
        manual_check_for_empty_string_match(r, errs, (r"$\b", Token))
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_manual_empty_string_when_pop(self):
        # default() is handled in cmdline.py
        r = Regex.get_parse_tree(r"")
        errs = []
        manual_check_for_empty_string_match(r, errs, (r"", Token, "#pop"))
        print(errs)
        self.assertEqual(len(errs), 1)

    def test_manual_zerowidth_match(self):
        # This one shouldn't produce an error.
        r = Regex.get_parse_tree(r"$\b")
        errs = []
        manual_check_for_empty_string_match(r, errs, (r"$\b", Token, "#pop"))
        print(errs)
        self.assertEqual(len(errs), 0)

    def test_checker_message_ids_are_unique(self):
        # Checkers are often written independently against the same base, so
        # it's easy for two of them to pick the same "num" by coincidence
        # (this has happened twice: message 126 across #52/#53/#54, and
        # message 129 across #55/#56/#57/#58/#59). Statically walk each
        # checker's source rather than running it, since triggering every
        # checker requires a matching pattern for each.
        import ast
        import inspect

        import regexlint.checkers as checkers_module

        prefixes = ("check_", "bygroups_check_", "groups_check_")
        tree = ast.parse(inspect.getsource(checkers_module))
        owner_by_num = {}
        for node in tree.body:
            if not (
                isinstance(node, ast.FunctionDef) and node.name.startswith(prefixes)
            ):
                continue
            for stmt in ast.walk(node):
                if (
                    isinstance(stmt, ast.Assign)
                    and len(stmt.targets) == 1
                    and isinstance(stmt.targets[0], ast.Name)
                    and stmt.targets[0].id == "num"
                    and isinstance(stmt.value, ast.Constant)
                ):
                    num = stmt.value.value
                    self.assertNotIn(
                        num,
                        owner_by_num,
                        "Message id %r is used by both %s and %s"
                        % (num, owner_by_num.get(num), node.name),
                    )
                    owner_by_num[num] = node.name
