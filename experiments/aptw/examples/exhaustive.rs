//! Check every combination of 4 live files and 2 × 4 backup files on disk.
//! Run with `cargo run --release --example exhaustive > cases.csv`.
//! A set bit means the bytes match the original. Bit 0 is NAMES[0].
use aptw::{init, Store, NAMES};
use std::env;
use std::fs;
use std::io::{self, BufWriter, Write};
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

const ALL: u8 = 0b1111;
const LIVE: &str = "g00000000";
type Files = [Vec<u8>; 4];

struct Sandbox(PathBuf);

impl Sandbox {
    fn new() -> io::Result<Self> {
        let stamp = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        let path = env::temp_dir().join(format!("aptw-check-{}-{stamp}", std::process::id()));
        // Never adopt an existing directory, even on a name collision.
        fs::create_dir(&path)?;
        Ok(Self(path))
    }
}

impl Drop for Sandbox {
    fn drop(&mut self) {
        if let Err(e) = fs::remove_dir_all(&self.0) {
            eprintln!("Could not clean up {}: {e}", self.0.display());
        }
    }
}

fn read_files(dir: &Path) -> io::Result<Files> {
    let mut files = Files::default();
    for (dst, name) in files.iter_mut().zip(NAMES) {
        *dst = fs::read(dir.join(name))?;
    }
    Ok(files)
}

fn inject(dir: &Path, original: &Files, mask: u8) -> io::Result<Files> {
    let mut expected = original.clone();
    for (i, bytes) in expected.iter_mut().enumerate() {
        if mask & (1 << i) == 0 {
            *bytes.last_mut().expect("demo file must be nonempty") ^= 1;
            fs::write(dir.join(NAMES[i]), bytes)?;
        }
    }
    Ok(expected)
}

// Independent oracle. Each damaged file needs at least one intact copy.
// Count the least distinct sources required, not the number of damaged files.
fn minimum(live: u8, a: u8, b: u8) -> Option<usize> {
    if live == ALL {
        Some(0)
    } else if live | a == ALL || live | b == ALL {
        Some(1)
    } else if live | a | b == ALL {
        Some(2)
    } else {
        None
    }
}

// A-first control. Count attempted backup reads and distinct sources with
// usable bytes so far, even when the next missing file forces a stop.
fn greedy(live: u8, a: u8, b: u8) -> (usize, usize) {
    let mut probes = 0;
    let (mut used_a, mut used_b) = (false, false);
    for bit in [1, 2, 4, 8] {
        if live & bit != 0 {
            continue;
        }
        probes += 1;
        if a & bit != 0 {
            used_a = true;
        } else {
            probes += 1;
            if b & bit == 0 {
                break;
            }
            used_b = true;
        }
    }
    (probes, used_a as usize + used_b as usize)
}

fn check(root: &Path, live: u8, a: u8, b: u8, csv: &mut impl Write) -> io::Result<()> {
    let pin = init(root, None)?;
    let pointer = root.join("ACTIVE");
    let before = fs::read_to_string(&pointer)?;
    assert_eq!(before.trim(), LIVE);
    let clean = read_files(&root.join(LIVE))?;
    let masks = [(LIVE, live), ("A", a), ("B", b)];
    let mut snapshots = Vec::new();
    for (dir, mask) in masks {
        let path = root.join(dir);
        let bytes = inject(&path, &clean, mask)?;
        assert_eq!(read_files(&path)?, bytes, "bad fixture {root:?}/{dir}");
        snapshots.push((path, bytes));
    }

    let store = Store::open(root, &pin)?;
    let result = store.tick()?;
    let after = fs::read_to_string(&pointer)?;
    let expected = minimum(live, a, b);
    let actual = result.data.is_some();
    let route: String = result
        .route
        .iter()
        .map(|&s| if s == '=' { 'L' } else { s })
        .collect();
    assert_eq!(actual, expected.is_some(), "{root:?} {:?}", result.trace);
    // Neither successful repairs nor failures may modify the previous
    // generation or attempt to "heal" either reference in place.
    for (path, bytes) in snapshots {
        assert_eq!(read_files(&path)?, bytes, "modified {path:?}");
    }

    let mut sources = 0;
    if let Some(required) = expected {
        assert_eq!(result.data.as_ref(), Some(&clean), "response {root:?}");
        let active = after.trim();
        assert!(active.starts_with('g') && active[1..].bytes().all(|x| x.is_ascii_digit()));
        assert_eq!(active != LIVE, live != ALL, "generation {root:?}");
        assert_eq!(read_files(&root.join(active))?, clean, "disk {root:?}");
        for (i, source) in result.route.iter().enumerate() {
            let bit = 1 << i;
            let valid = match source {
                '=' => live & bit != 0,
                'A' => live & bit == 0 && a & bit != 0,
                'B' => live & bit == 0 && b & bit != 0,
                _ => false,
            };
            assert!(valid, "route {route} at {root:?}, file {}", NAMES[i]);
        }
        sources = route.contains('A') as usize + route.contains('B') as usize;
        assert_eq!(sources, required, "nonminimal {route} at {root:?}");
    } else {
        assert_eq!(after, before, "published on failure {root:?}");
    }

    let (greedy_probes, greedy_sources) = greedy(live, a, b);
    let whole = live == ALL || a == ALL || b == ALL;
    writeln!(
        csv,
        "{live},{a},{b},{},{},{route},{},{sources},{greedy_probes},{greedy_sources},{},1",
        expected.is_some() as u8,
        actual as u8,
        result.probes,
        whole as u8
    )
}

fn main() -> io::Result<()> {
    let sandbox = Sandbox::new()?;
    let mut csv = BufWriter::new(io::stdout().lock());
    writeln!(
        csv,
        "live,a,b,expected,actual,route,probes,sources,greedy_probes,greedy_sources,whole,checked"
    )?;
    let mut count = 0;
    for live in 0..=ALL {
        for a in 0..=ALL {
            for b in 0..=ALL {
                let root = sandbox.0.join(format!("l{live}-a{a}-b{b}"));
                check(&root, live, a, b, &mut csv).map_err(|e| {
                    io::Error::new(e.kind(), format!("live={live} a={a} b={b}: {e}"))
                })?;
                fs::remove_dir_all(root)?;
                count += 1;
            }
        }
        if count % 1024 == 0 {
            csv.flush()?;
            eprintln!("checked {count}/4096");
        }
    }
    csv.flush()
}
