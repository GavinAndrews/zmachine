"""Headless playthrough tests for Adventure (data/ADVENT.Z5).

Graham Nelson's Inform port of Crowther & Woods' Adventure is a V5 story
file, so it exercises the V5-only opcodes (catch/throw, call_1n/2n,
check_arg_count, tokenise, copy_table, EXT save/restore...) that none of the
V3/V4 Infocom games touch.

Run from infocomm/tests:  python -m unittest AdventTests
"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))

from Machine import build_machine                       # noqa: E402
from HeadlessScreen import HeadlessScreen, StopExecution  # noqa: E402
from Instructions import _UndoPerformed                  # noqa: E402

GAME = os.path.join(HERE, '..', '..', 'data', 'ADVENT.Z5')


class QueuedInputScreen(HeadlessScreen):
    """HeadlessScreen fed from a list of lines, as if typed at the keyboard.

    Unlike scripted replay, this doesn't make save skip writing the file, so
    save/restore go through the real Quetzal code.
    """
    def __init__(self, lines):
        super().__init__()
        self._lines = list(lines)

    def read_line(self, max_chars=80, time_tenths=0, time_routine_cb=None):
        if not self._lines:
            raise StopExecution('input exhausted')
        return self._lines.pop(0)


def play(commands, gameplay_dir=None):
    screen = QueuedInputScreen(commands)
    screen.init()
    processor = build_machine(GAME, screen, seed=1, gameplay_dir=gameplay_dir)
    for _ in range(3_000_000):
        try:
            processor.next_instruction()
        except StopExecution:
            break
        except _UndoPerformed:
            pass
    return screen.lower_text()


class AdventTests(unittest.TestCase):

    def assertNoRuntimeErrors(self, text):
        # Inform reports run-time errors as text rather than crashing.
        self.assertNotIn('Programming error', text)

    def test_boots_to_first_room(self):
        text = play(['look'])
        self.assertIn('By Will Crowther (1976) and Don Woods (1977)', text)
        self.assertIn('At End Of Road', text)
        self.assertNoRuntimeErrors(text)

    def test_moves_takes_objects_and_opens_grate(self):
        text = play(['in', 'take lamp', 'take keys', 'inventory', 'out', 'south', 'south', 'south',
                     'unlock grate with keys', 'open grate', 'down'])
        self.assertIn('Inside Building', text)
        self.assertIn('a brass lantern', text)
        self.assertIn('You unlock the steel grate.', text)
        self.assertIn('Below the Grate', text)
        self.assertNoRuntimeErrors(text)

    def test_separators_are_words(self):
        text = play(['in. take lamp, keys', 'inventory'])
        self.assertIn('Inside Building', text)
        self.assertIn('a set of keys', text)
        self.assertIn('a brass lantern', text)

    def test_save_and_restore(self):
        with tempfile.TemporaryDirectory() as gameplay_dir:
            text = play(['in', 'take lamp', 'save', 'slot1', 'out', 'restore', 'slot1', 'look', 'inventory'],
                        gameplay_dir=gameplay_dir)
            self.assertTrue(os.path.exists(os.path.join(gameplay_dir, 'slot1')))
        after_restore = text[text.rindex('Restore from file:'):]
        self.assertIn('Inside Building', after_restore)
        self.assertIn('a brass lantern', after_restore)
        self.assertNoRuntimeErrors(text)


if __name__ == '__main__':
    unittest.main()
