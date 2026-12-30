//! The low nibble denotes the A copy of each file, the high nibble the B copy.
//! A hypothesis is a set of usable copies, not a claim about the cause of damage.
use crate::NAMES;

struct World {
    good: u8,
    // A bitset of minimum-source actions. Action k takes file i from B iff k has bit i.
    optimal: u16,
}

fn required(damage: u8, from_b: u8) -> u8 {
    (damage & !from_b) | ((from_b & damage) << 4)
}

// NL-SIE adaptation: try each intervention, propagate through all four predicates,
// and retain every equally cheap effective intervention.
fn viable(damage: u8, good: u8) -> u16 {
    let mut best = 3;
    let mut choices = 0;
    for b in 0u8..16 {
        if b & !damage != 0 {
            continue;
        }
        let action = required(damage, b);
        let after = (!damage | (good & action) | ((good & action) >> 4)) & 15;
        if after != 15 {
            continue;
        }
        let cost = u8::from(b != 0) + u8::from(b != damage);
        if cost < best {
            best = cost;
            choices = 0;
        }
        if cost == best {
            choices |= 1u16 << b;
        }
    }
    choices
}

pub(crate) struct Plan {
    pub route: [char; 4],
    pub probes: usize,
    pub bytes: [Option<Vec<u8>>; 4],
    pub found: bool,
}

// Aion-Kairos: stop inference once an action is optimal in every remaining world.
// With no common action, ask the most balanced binary question. Equal split
// scores prefer the question used in more still-optimal plans, then lower id.
// A guessed copy is NEVER published without reading and validating it.
pub(crate) fn select<F>(damage: u8, mut read: F, trace: &mut Vec<String>) -> Plan
where
    F: FnMut(usize, usize) -> Option<Vec<u8>>,
{
    debug_assert!((1..16).contains(&damage));
    let scope = damage | (damage << 4);
    let mut worlds: Vec<World> = (0..=255u8)
        .filter(|m| m & !scope == 0)
        .filter(|m| (m | (m >> 4)) & damage == damage)
        .map(|good| World {
            good,
            optimal: viable(damage, good),
        })
        .collect();
    let mut plan = Plan {
        route: std::array::from_fn(|i| if damage & (1 << i) == 0 { '=' } else { '?' }),
        probes: 0,
        bytes: Default::default(),
        found: false,
    };
    let mut cache: [Option<Vec<u8>>; 8] = Default::default();
    let mut asked = 0u8;
    trace.push(format!("worlds={} damage={damage:04b}", worlds.len()));
    while !worlds.is_empty() {
        let common = worlds.iter().fold(u16::MAX, |m, w| m & w.optimal);
        // A failed copy leaves a single putative source. Confirm it immediately:
        // all remaining worlds can be wrong about availability.
        let must = worlds.iter().fold(255u8, |m, w| m & w.good) & !asked;
        let (q, kind) = if must != 0 {
            (must.trailing_zeros() as usize, "confirm")
        } else if common != 0 {
            let b = common.trailing_zeros() as u8;
            let need = required(damage, b) & !asked;
            if need == 0 {
                for i in 0..4 {
                    if damage & (1 << i) == 0 {
                        continue;
                    }
                    let k = usize::from(b & (1 << i) != 0);
                    plan.bytes[i] = cache[i + 4 * k].take();
                    plan.route[i] = ['A', 'B'][k];
                }
                plan.found = true;
                trace.push(format!(
                    "common={} route={}",
                    worlds.len(),
                    plan.route.iter().collect::<String>()
                ));
                return plan;
            }
            (need.trailing_zeros() as usize, "confirm")
        } else {
            let q = (0..8)
                .filter(|q| (scope & !asked & (1 << q)) != 0)
                .max_by_key(|&q| {
                    let yes = worlds.iter().filter(|w| w.good & (1 << q) != 0).count();
                    let used = worlds
                        .iter()
                        .filter(|w| {
                            (0..16u8).any(|b| {
                                w.optimal & (1u16 << b) != 0 && required(damage, b) & (1 << q) != 0
                            })
                        })
                        .count();
                    (yes.min(worlds.len() - yes), used, 7 - q)
                });
            let Some(q) = q else { break };
            (q, "split")
        };
        let bit = 1u8 << q;
        let prev = worlds.len();
        let yes = worlds.iter().filter(|w| w.good & bit != 0).count();
        cache[q] = read(q / 4, q % 4);
        let valid = cache[q].is_some();
        asked |= bit;
        plan.probes += 1;
        worlds.retain(|w| (w.good & bit != 0) == valid);
        trace.push(format!(
            "{kind} {}/{} {yes}:{} valid={valid} {prev}->{}",
            ['A', 'B'][q / 4],
            NAMES[q % 4],
            prev - yes,
            worlds.len()
        ));
    }
    trace.push("HOLD no verified cover".into());
    plan
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn never_assume_the_last_remaining_source_is_good() {
        let mut t = vec![];
        let p = select(1, |_, _| None, &mut t);
        assert!(!p.found);
        assert_eq!(p.probes, 2);
        assert!(t
            .iter()
            .any(|s| s.contains("confirm B/index.txt") && s.contains("1->0")));
    }
    #[test]
    fn intervention_sets_not_just_feasibility() {
        assert_eq!(viable(3, 0b0011_0011), (1 << 0) | (1 << 3));
        assert_eq!(viable(3, 0b0001_0010), 1 << 1);
        assert_eq!(viable(3, 0b0000_0010), 0);
    }
    #[test]
    fn all_states_and_no_duplicate_observations() {
        for damage in 1..16u8 {
            for mask in 0..=255u8 {
                let mut seen = 0u8;
                let p = select(
                    damage,
                    |k, i| {
                        let bit = 1 << (4 * k + i);
                        assert_eq!(seen & bit, 0);
                        assert_ne!(damage & (1 << i), 0);
                        seen |= bit;
                        (mask & bit != 0).then(|| vec![i as u8])
                    },
                    &mut vec![],
                );
                assert_eq!(p.found, (mask | (mask >> 4)) & damage == damage);
                if p.found {
                    let both = p.route.contains(&'A') && p.route.contains(&'B');
                    assert_eq!(
                        both,
                        (mask & damage != damage) && ((mask >> 4) & damage != damage)
                    );
                }
            }
        }
    }
}
