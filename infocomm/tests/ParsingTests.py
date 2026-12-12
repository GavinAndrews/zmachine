"""Dictionary lookup and input tokenising against ZORK1.DAT.

Run from infocomm/tests:  python -m unittest ParsingTests
"""
import os
import sys
import unittest
from array import array

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))

from AbbreviationTable import AbbreviationTable      # noqa: E402
from DictionaryTable import DictionaryTable          # noqa: E402
from Header import Header                            # noqa: E402
from HeadlessScreen import HeadlessScreen            # noqa: E402
from Machine import build_machine                    # noqa: E402
from Utils import Utils                              # noqa: E402
from ZStrings import convertToEncodedWords, toZString  # noqa: E402

GAME = os.path.join(HERE, '..', '..', 'data', 'ZORK1.DAT')


class ParsingTests(unittest.TestCase):

    def setUp(self):
        with open(GAME, mode='rb') as file:
            self.memory = array('B', file.read())
        self.header = Header(self.memory)
        self.abbreviations = AbbreviationTable(start_location=self.header.FWORDS, memory=self.memory)
        self.dictionary = DictionaryTable(self.header.VOCAB, self.memory, self.abbreviations,
                                          game_version=self.header.ZVERSION_version)

    def lookup(self, word):
        return self.dictionary.find_phrase(convertToEncodedWords(word, self.dictionary.dictionary_entry_key_words))

    def test_known_word_is_found(self):
        address = self.lookup('examine')
        self.assertIsNotNone(address)
        entry = self.dictionary.entry_at(address)
        self.assertEqual(entry.get_start_address(), address)
        # V3 dictionary keys hold the first 6 Z-characters of the word.
        self.assertEqual(toZString(address, self.memory, self.abbreviations, count=2), 'examin')

    def test_unknown_word_is_not_found(self):
        self.assertIsNone(self.lookup('qwzx'))

    def test_only_first_six_letters_count(self):
        # V3 dictionary keys hold 6 Z-characters, so any word starting
        # "ghosts" matches the dictionary's "ghosts".
        self.assertIsNotNone(self.lookup('ghosts'))
        self.assertEqual(self.lookup('ghostsocks'), self.lookup('ghosts'))

    def test_separators_are_in_the_dictionary(self):
        separators = self.dictionary.get_seperators()
        self.assertIn(',', separators)
        self.assertIsNotNone(self.lookup(','))

    def test_tokenise_writes_parse_buffer(self):
        """The interpreter's own tokeniser: spaces dropped, separators are words, unknown words map to 0."""
        processor = build_machine(GAME, HeadlessScreen())
        memory = processor.memory
        parse_addr = 0x2000   # scratch area in dynamic memory, well below static memory
        memory[parse_addr] = 10   # max tokens
        text = 'examine,     ghostsocks qwzx'
        processor.instructions._tokenise(text, parse_addr, processor.dictionary, False)

        tokens = []
        for i in range(memory[parse_addr + 1]):
            addr = parse_addr + 2 + 4 * i
            tokens.append((Utils.mread_word(memory, addr), memory[addr + 2], memory[addr + 3]))

        # (dictionary address, length, position in text buffer; V3 text starts at byte 1)
        self.assertEqual(tokens, [
            (self.lookup('examine'), 7, 1),
            (self.lookup(','), 1, 8),
            (self.lookup('ghosts'), 10, 14),   # matched on its first 6 letters
            (0, 4, 25),                         # not in the dictionary
        ])


if __name__ == '__main__':
    unittest.main(verbosity=2)
