"""Reserve the unused tail of the original schedule for record checks."""
from e1 import b, MASKS, OWN, ORDER, groups, settled, write, original

def audit_query(main, alt, role, used, policy):
    pool = [q for q in b.Q if q // 16 == role and q not in used]
    if policy == 'first':
        return pool[0]
    return max(pool, key=lambda q: b.keep(alt, q, 1 - b.pred(main)[q]).bit_count())

def inspect(j, main, alt, policy):
    used, audits = [], 0
    for role in ORDER:
        if settled(main):
            if not alt:
                break
            q = audit_query(main, alt, role, used, policy)
            audits += 1
        else:
            q = b.choose(main, role, OWN, used)
        used.append(q)
        v = b.ans(j, q)
        main, alt = b.keep(main, q, v), b.keep(alt, q, v)
        assert main or alt
        if not main:
            return True, audits, len(used)
    return False, audits, len(used)

def run():
    for mask in MASKS:
        values, states = groups(mask)
        for flip in (0, 1):
            for policy in ('first', 'disagree'):
                rows = []
                for j, code in enumerate(values):
                    main, alt = states[code ^ flip], states[1 ^ code ^ flip]
                    detected, audits, total = inspect(j, main, alt, policy)
                    old, steps = original(j, main)
                    assert steps + audits == total <= 10
                    assert not detected or flip
                    assert old != 'detected' or detected
                    rows.append((detected, audits, total, audits > 0, audits > 0 and detected))
                yield mask, flip, policy, *map(sum, zip(*rows))

if __name__ == '__main__':
    write(2, 'mask flip policy detected audit_queries queries audited newly_detected', run())
