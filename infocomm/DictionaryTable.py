import bisect
from collections import UserList

from DictionaryTableEntry import DictionaryTableEntry
from Utils import Utils


class DictionaryTable:
    def __init__(self, start_location, memory, abbreviations, game_version=3):
        self.header_start = start_location
        self.memory = memory
        self.abbreviations = abbreviations
        self.game_version = game_version

        self.num_separators = memory[start_location]
        start_location += 1

        self.separators = memory[start_location: start_location + self.num_separators]

        start_location += self.num_separators

        self.entry_length = memory[start_location]
        start_location += 1

        self.word_count = int.from_bytes(self.memory[start_location:start_location + 2], 'big')
        start_location += 2

        self.dictionary_start = start_location

        # V1-3: 2 key words (4 bytes), V4+: 3 key words (6 bytes)
        self.dictionary_entry_key_words = 2 if game_version <= 3 else 3

        self.dictionary_keys = DictionaryKeys(self.memory, self.dictionary_start, self.word_count,
                                              self.entry_length, self.dictionary_entry_key_words)

    def dump(self):
        print(f"{self.header_start:04X} {self.num_separators:02X}")
        print(f"{self.header_start:04X}", end="")
        for b in self.separators:
            print(f" {b:02X}", end="")
        print()
        print(f"{self.header_start:04X} {self.entry_length:02X}                     {self.entry_length:3} entry size")
        print(
            f"{self.header_start:04X} {self.memory[self.header_start]:02X} {self.memory[self.header_start + 1]:02X}                {self.word_count:5} word count")
        print(f"{self.dictionary_start:04X}                            Dict Start")

    def get_seperators(self):
        return [chr(s) for s in self.separators]

    def get_word_count(self):
        return self.word_count

    def find(self, n):
        """Entry by 1-based entry number."""
        return DictionaryTableEntry(self.dictionary_start + (n - 1) * self.entry_length, self.memory,
                                    self.entry_length, self.abbreviations)

    def entry_at(self, address):
        """Entry at a memory address, e.g. as returned by find_phrase()."""
        return DictionaryTableEntry(address, self.memory, self.entry_length, self.abbreviations)

    def find_phrase(self, words):
        """Binary-search for an encoded word; returns the entry's memory address, or None."""
        i = bisect.bisect_left(self.dictionary_keys, words)
        if i < len(self.dictionary_keys) and self.dictionary_keys[i] == DictionaryKey(words):
            # Convert index to memory address
            # i is 0-based, so entry number is i
            address = self.dictionary_start + (i) * self.entry_length
            return address
        else:
            return None


class DictionaryKey(UserList):
    def __init__(self, words):
        super().__init__(words)

    def __repr__(self):
        return f"DictionaryKey({self.data})"


class DictionaryKeys:
    def __init__(self, memory, dictionary_start, word_count, entry_length, dictionary_entry_key_words):
        self.memory = memory
        self.dictionary_start = dictionary_start
        self.word_count = word_count
        self.entry_length = entry_length
        self.dictionary_entry_key_words = dictionary_entry_key_words

    def __getitem__(self, index):
        memory_address = self.dictionary_start + (index) * self.entry_length
        words = []
        for _ in range(self.dictionary_entry_key_words):
            word = Utils.mread_word(self.memory, memory_address)
            memory_address += 2
            words.append(word)
        return DictionaryKey(words)

    def __len__(self):
        return self.word_count