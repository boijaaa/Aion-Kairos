"""Independent small checks for the numerical experiment. Run without -O."""
import arena as a
import methods as m
import peer
import numpy as np
from unittest.mock import patch


def test_worlds():
    # Compare the partition into old and new rule orbits by tensor transposition.
    groups = []
    for key, values in a.rules.items():
        cube = np.array(values).reshape((2,) * 4)
        perms = {tuple(cube.transpose(p).ravel()) for p in a.permutations(range(4))}
        if key.startswith('N'):
            assert tuple(values) == min(perms)
        assert all(g.isdisjoint(perms) for g in groups)
        groups.append(perms)
    assert len(groups) == 28
    assert len(set.union(*groups[:6])) == 43
    assert len(set.union(*groups[6:])) == 123
    assert set.union(*groups) == set(map(tuple, a.H))


def test_rank():
    # One admissible world per possible observation mask. The second version
    # flips *all* hidden labels, even when this makes a nonmonotone world.
    im = np.arange(len(a.masks))
    rng = np.random.default_rng(91600)
    truth = rng.choice(a.HM, size=len(im))
    other = truth ^ ~a.masks
    def run(labels):
        return a.rank(np.random.default_rng(91601), im, labels & a.masks)
    state, top = run(truth)
    state2, top2 = run(other)
    assert np.array_equal(state, state2) and np.array_equal(top, top2)
    assert top.shape == (12870, 5) and (top < 166).all()
    assert np.all(np.diff(np.sort(top.astype(int), axis=1), axis=1) > 0)
    # The rank interface refuses even a single unmasked hidden bit.
    try:
        a.rank(rng, im[:1], (truth[:1] & a.masks[:1]) | ~a.masks[:1])
    except AssertionError:
        pass
    else:
        raise AssertionError('Unmasked hidden labels accepted')
    # Use direct matching and an explicit list of remaining candidates.
    uniform = np.random.default_rng(91601).random((5, len(im)))
    lookup = [int(v) for v in a.HM]
    for i in range(0, len(im), 37):
        mask, label = int(a.masks[i]), int(truth[i])
        errors = [((t ^ label) & mask).bit_count() for t in lookup]
        assert int(state[i]) == min(errors.count(0), 5) - 1
        for j in range(5):
            smallest = min(errors)
            eligible = [k for k, e in enumerate(errors) if e == smallest]
            picked = eligible[int(uniform[j, i] * len(eligible))]
            assert int(top[i, j]) == picked
            errors[picked] = 99
    # Check the best five scores on all masks in small batches, without cache.
    for start in range(0, len(im), 512):
        z = slice(start, start + 512)
        d = np.bitwise_count((truth[z, None] ^ a.HM) & a.masks[z, None])
        assert np.array_equal(np.sort(d, axis=1)[:, :5], np.take_along_axis(d, top[z], axis=1))
        assert np.array_equal(state[z], np.minimum(5, (d == 0).sum(axis=1)) - 1)
    return top


def test_reply(top):
    # Deliberately mix all physical IDs and silence in one batch.
    n = 24
    ids = np.repeat(np.arange(m.Q + 1), n)
    np.random.default_rng(91602).shuffle(ids)
    t = top[:len(ids)]
    received = a.obtain(t, ids)
    assert not received[ids == m.NONE].any()
    for j, q in enumerate(a.QUEST):
        assert np.array_equal(received[ids == j], peer.answer(a.H[t[ids == j]], q))
    assert len(a.QUEST) == m.Q == 480


def test_score():
    rng = np.random.default_rng(91603)
    batch = a.Batch(rng, np.arange(28), 280, balanced=True)
    # Verify the Batch boundary directly, not just its standalone rank function.
    modified = batch.truth ^ ~batch.mask
    class ChangedTargets:
        def __getitem__(self, pair):
            assert np.array_equal(pair[0], batch.kind)
            assert np.array_equal(pair[1], batch.perm)
            return modified
    with patch.object(a, 'W', ChangedTargets()):
        other = a.Batch(np.random.default_rng(91603), np.arange(28), 280, balanced=True)
    for field in ('im', 's', 'top', 'probe'):
        assert np.array_equal(getattr(other, field), getattr(batch, field))
    for k in range(5):
        choices = np.full(280, k)
        assert np.array_equal(other.reward(choices), 1 - batch.reward(choices))
        reward, wrong = batch.reward(choices), batch.wrong(choices)
        for i in range(280):
            probe, mask = int(batch.probe[i]), int(batch.mask[i])
            assert probe.bit_count() == 1 and not probe & mask
            target = a.World[batch.kind[i], batch.perm[i]]
            table = a.H[batch.top[i, k]]
            bad = sum(1 << j for j in range(16)
                      if not (mask >> j) & 1 and target[j] != table[j])
            assert int(wrong[i]) == bad and int(reward[i]) == int(not bad & probe)


def test_first():
    # Scalar reference from raw tuples, using no flattened indexes or bincount.
    rng = np.random.default_rng(91604)
    s, q, b, r, y = [rng.integers(limit, size=48000) for limit in (5, 481, 2, 5, 2)]
    b[q == 480] = 0
    ranks, best, rate, n, h = m.first(s, q, b, r, y)
    counts, wins = {}, {}
    for st, question, bit, rank, result in zip(s, q, b, r, y):
        for key in [(st, rank), (st, question, bit, rank)]:
            counts[key] = counts.get(key, 0) + 1
            wins[key] = wins.get(key, 0) + int(result)
    for st in range(5):
        base = [wins[st, j] / counts[st, j] for j in range(5)]
        assert np.array_equal(base, rate[st])
        values = []
        for question in range(481):
            weight = 0
            total = 0.
            for bit in (0, 1):
                means = []
                mass = 0
                for rank in range(5):
                    key = (st, question, bit, rank)
                    size, success = counts.get(key, 0), wins.get(key, 0)
                    assert n[key] == size and h[key] == success
                    means.append((success + 20 * base[rank]) / (size + 20))
                    mass += size
                which = base if question == 480 else means
                assert ranks[st, question, bit] == which.index(max(which))
                weight += mass
                total += mass * max(means)
            values.append(total / max(1, weight))
        assert list(best[st]) == sorted(range(480), key=lambda j: -values[j])[:24]


def test_race():
    # Tied best questions must keep menu order. A final tie must pick silence.
    menu = np.array([[17, 2, 199, 9]] * 5)
    rows = []
    for st in range(5):
        for q, wins, trials in [(480, st + 1, 6), (17, 4, 6), (2, 2, 3),
                                (199, 3, 5), (9, 1, 2)]:
            rows.extend((st, q, int(i < wins)) for i in range(trials))
    s, q, y = np.array(rows).T
    best, which, n, h = m.race(s, q, y, menu, 2)
    assert best.tolist() == [[17, 2]] * 5
    assert which.tolist() == [[480, 17, 2, 199, 9]] * 5
    assert n.tolist() == [[6, 6, 3, 5, 2]] * 5
    assert h.tolist() == [[i + 1, 4, 2, 3, 1] for i in range(5)]
    final, *_ = m.race(s, q, y, menu[:, :1], 0)
    assert final.tolist() == [17, 17, 17, 480, 480]


def main():
    if not __debug__:
        raise RuntimeError('Run without -O')
    a.init_cache()
    test_worlds()
    top = test_rank()
    test_reply(top)
    test_score()
    test_first()
    test_race()
    print('Verified 28 families, 12,870 masks, 480 questions, rewards, rankings and selection.')


if __name__ == '__main__':
    main()
