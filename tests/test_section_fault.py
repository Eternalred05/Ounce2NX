"""Packed memory with the exception entry itself, on an emulated Horizon kernel (qemu-aarch64)."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CC = shutil.which('aarch64-linux-gnu-gcc')
QEMU = shutil.which('qemu-aarch64')
TLS = ('mrs     \\1, tpidr_el0\n'
       '    add     \\1, \\1, :tprel_hi12:t_tls, lsl #12\n'
       '    add     \\1, \\1, :tprel_lo12_nc:t_tls')


def build(root, directory):
    """The test of the sources at root (a tree of the repo): its binary."""
    asm = (root / 'src/runtime/commit_asm.s').read_text()
    asm = re.sub(r'\bsvc(\s+)#', r'brk\1#', asm)
    asm, n = re.subn(r'mrs\s+(x\d+), tpidrro_el0', TLS, asm)
    assert n
    (directory / 'commit_asm.S').write_text(asm)
    binary = directory / 'section_fault'
    old = 'o2n_pause_thread' not in (root / 'include/o2n/reclaim.h').read_text()
    no_card = not (root / 'include/o2n/packcard.h').exists()
    no_batch = 'o2n_pack_batch_begin' not in (root / 'include/o2n/pack.h').read_text()
    subprocess.run([CC, *(['-DO2N_TEST_OLD'] if old else []),
                    *(['-DO2N_TEST_NO_CARD'] if no_card else []),
                    *(['-DO2N_TEST_NO_BATCH'] if no_batch else []),
                    '-O2', '-g', '-Wall', '-static', '-pthread', '-fno-builtin-printf',
                    '-I', str(ROOT / 'tests/section_fault'), '-I', str(root / 'include'),
                    str(ROOT / 'tests/section_fault_aarch64.c'), str(directory / 'commit_asm.S'),
                    str(root / 'src/runtime/pack.c'), str(root / 'src/common/commit.c'),
                    str(root / 'src/common/giveback.c'), '-o', str(binary)], check=True)
    return binary


@unittest.skipUnless(CC and QEMU, 'aarch64-linux-gnu-gcc and qemu-aarch64 required')
class SectionFault(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.binary = build(ROOT, Path(cls.temp.name))

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def run_mode(self, *mode):
        r = subprocess.run([QEMU, '-cpu', 'cortex-a57', str(self.binary), *mode],
                           capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def test_every_fault_in_a_section_is_served(self):
        self.assertIn('unit passed', self.run_mode('unit'))

    def test_a_packed_chunk_in_a_section_does_not_loop(self):
        self.assertIn('came through', self.run_mode('loop'))

    def test_a_count_left_set_does_not_refuse_pauses_for_good(self):
        self.assertIn('held passed', self.run_mode('held'))

    def test_a_lock_in_a_packed_chunk_is_taken_once(self):
        self.assertIn('locks passed', self.run_mode('locks', '5'))

    def test_no_write_is_lost_while_chunks_are_packed(self):
        self.assertIn('stress passed', self.run_mode('stress', '5'))

    def test_a_thread_without_memory_keeps_no_other_fault_out(self):
        self.assertIn('aside passed', self.run_mode('aside'))

    def test_chunks_come_back_whole_from_the_card(self):
        self.assertIn('card passed', self.run_mode('card'))

    def test_a_card_read_keeps_no_fault_out(self):
        self.assertIn('reader passed', self.run_mode('reader'))

    def test_no_pack_pause_is_lost_to_a_card_read(self):
        self.assertIn('batch passed', self.run_mode('batch'))

    def test_many_threads_wait_for_memory_and_go_on(self):
        self.assertIn('crowd passed', self.run_mode('crowd', '5'))

    def test_no_write_is_lost_with_the_store_on_a_bad_card(self):
        self.assertIn('stress passed', self.run_mode('stress', '5', 'card'))
        self.assertIn('locks passed', self.run_mode('locks', '5', 'card'))


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == '--build':
        out = Path(sys.argv[3])
        out.mkdir(parents=True, exist_ok=True)
        print(build(Path(sys.argv[2]), out))
    else:
        unittest.main()
