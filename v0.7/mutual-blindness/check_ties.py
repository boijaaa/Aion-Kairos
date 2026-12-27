"""Exercise the actual world.c tie rules on the 480-circuit world in both builds."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEST = r'''
#include "world.c"
#include <assert.h>

static void add(u64 *pool, int h) {
    pool[h / 64] |= 1ULL << (h % 64);
}

int main(void) {
    init();
    u64 pool[WD] = {0};
    assert(nearest(0, pool) == -1);
    // 8, 16 and 320 are one edit from 0. Circuit 479 is farther away.
    assert(D[0][8] == 1 && D[0][16] == 1 && D[0][320] == 1 && D[0][479] > 1);
    add(pool, 8);
    add(pool, 16);
    assert(nearest(0, pool) == EXPECT_LOCAL);
    add(pool, 320);
    add(pool, 479);
    assert(nearest(0, pool) == EXPECT_GLOBAL);
    assert(other(0, pool, KINDMASK) == 8);
    u64 ends[WD] = {0};
    add(ends, 8);
    add(ends, 320);
    assert(S[8] != S[320]);
    assert(middle(320, 8, ends) == 8);
    return 0;
}
'''


def check():
    with tempfile.TemporaryDirectory() as tmp:
        binary = Path(tmp) / 'ties'
        for flags, local, across in [([], 8, 8), (['-DHIGHTIES'], 16, 320)]:
            subprocess.run(['gcc', '-O3', '-std=c11', '-fopenmp', '-DNI=4', *flags,
                            f'-DEXPECT_LOCAL={local}', f'-DEXPECT_GLOBAL={across}',
                            '-x', 'c', '-', '-o', str(binary)], cwd=HERE, input=TEST, text=True, check=True)
            subprocess.run([binary], check=True)
    print('Checked nearest within and across 64-bit blocks, other and middle in both builds')


if __name__ == '__main__':
    check()
