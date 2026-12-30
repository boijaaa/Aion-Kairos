//! APTW — local, integrity-gated recovery for four approved text resources.
#![forbid(unsafe_code)]

pub mod http;
mod planner;
use sha2::{Digest, Sha256};
use std::fs::{self, File, OpenOptions};
use std::io::{self, ErrorKind, Read, Write};
use std::path::{Path, PathBuf};

pub const NAMES: [&str; 4] = ["index.txt", "guide.txt", "status.txt", "contact.txt"];
const INITIAL: &str = "g00000000";
const MAX: u64 = 256 * 1024;
const MAX_GEN: usize = 128;
type CopySet = [Vec<u8>; 4];
type Checked = [Option<Vec<u8>>; 4];

fn invalid(msg: &str) -> io::Error {
    io::Error::new(ErrorKind::InvalidData, msg)
}
fn digest(b: &[u8]) -> String {
    format!("{:x}", Sha256::digest(b))
}
fn link(m: &fs::Metadata) -> bool {
    #[cfg(windows)]
    {
        use std::os::windows::fs::MetadataExt;
        if m.file_attributes() & 0x400 != 0 {
            return true;
        }
    }
    m.file_type().is_symlink()
}
fn directory(p: &Path) -> io::Result<()> {
    let m = fs::symlink_metadata(p)?;
    if link(&m) || !m.is_dir() {
        return Err(invalid("directory required, no links"));
    }
    Ok(())
}
fn regular(p: &Path) -> io::Result<()> {
    let m = fs::symlink_metadata(p)?;
    if link(&m) || !m.is_file() {
        return Err(invalid("regular file required, no links"));
    }
    Ok(())
}
fn read(p: &Path, max: u64) -> io::Result<Vec<u8>> {
    regular(p)?;
    let mut v = Vec::new();
    File::open(p)?.take(max + 1).read_to_end(&mut v)?;
    if v.len() as u64 > max {
        return Err(invalid("size limit exceeded"));
    }
    Ok(v)
}
fn put(p: &Path, data: &[u8]) -> io::Result<()> {
    let mut f = File::create_new(p)?;
    f.write_all(data)?;
    f.sync_all()
}
fn write_set(path: &Path, raw: &CopySet) -> io::Result<()> {
    for (i, s) in NAMES.iter().enumerate() {
        put(&path.join(s), &raw[i])?;
    }
    Ok(())
}
fn manifest(data: &CopySet) -> String {
    (0..4)
        .map(|i| format!("{}  {}\n", digest(&data[i]), NAMES[i]))
        .collect()
}
fn validate_pin(root: &Path, pin: &str) -> io::Result<[String; 4]> {
    directory(root)?;
    let raw = read(&root.join("MANIFEST"), 512)?;
    if digest(&raw) != pin {
        return Err(invalid("MANIFEST does not match the external pin"));
    }
    let s = std::str::from_utf8(&raw).map_err(|_| invalid("invalid MANIFEST"))?;
    let mut lines = s.lines();
    let mut hashes = [String::new(), String::new(), String::new(), String::new()];
    for (i, hash) in hashes.iter_mut().enumerate() {
        let Some((v, name)) = lines.next().and_then(|l| l.split_once("  ")) else {
            return Err(invalid("missing manifest entry"));
        };
        if name != NAMES[i]
            || v.len() != 64
            || !v
                .bytes()
                .all(|x| x.is_ascii_hexdigit() && !x.is_ascii_uppercase())
        {
            return Err(invalid("unexpected manifest entry"));
        }
        *hash = v.to_string();
    }
    if lines.next().is_some() {
        return Err(invalid("extra manifest entry"));
    }
    Ok(hashes)
}

/// Initialize a *new* directory. Only enroll reviewed inputs. Keep the returned
/// pin externally; never recompute it from the working directory at startup.
pub fn init(root: &Path, seed: Option<&Path>) -> io::Result<String> {
    let mut data = [
        "APTW / local bulletin\n",
        "Use /status.txt for the approved status.\n",
        "Service window: 09:00-17:00\n",
        "Local operations desk\n",
    ]
    .map(|s| s.as_bytes().to_vec());
    if let Some(p) = seed {
        directory(p)?;
        for (i, name) in NAMES.iter().enumerate() {
            data[i] = read(&p.join(name), MAX)?;
            std::str::from_utf8(&data[i]).map_err(|_| invalid("seed files must be UTF-8"))?;
        }
    }
    fs::create_dir(root)?;
    for s in [INITIAL, "A", "B"] {
        let dir = root.join(s);
        fs::create_dir(&dir)?;
        write_set(&dir, &data)?;
    }
    let m = manifest(&data);
    put(&root.join("MANIFEST"), m.as_bytes())?;
    put(&root.join("LOCK"), b"")?;
    put(&root.join("ACTIVE"), INITIAL.as_bytes())?;
    Ok(digest(m.as_bytes()))
}

pub struct Outcome {
    pub data: Option<CopySet>,
    pub probes: usize,
    pub route: [char; 4],
    pub trace: Vec<String>,
}

pub struct Store {
    root: PathBuf,
    pin: String,
    hashes: [String; 4],
    _lease: File,
    // The lease excludes other Store instances. Serialize calls on this instance too.
    gate: std::sync::Mutex<()>,
}

struct Staged {
    name: String,
}
struct Verified {
    name: String,
    data: CopySet,
}

fn bad_mask(s: &Checked) -> u8 {
    s.iter()
        .enumerate()
        .fold(0, |bad, (i, x)| bad | (u8::from(x.is_none()) << i))
}
fn complete(v: Checked) -> io::Result<CopySet> {
    if bad_mask(&v) != 0 {
        return Err(invalid("unverified snapshot"));
    }
    Ok(v.map(Option::unwrap))
}

// SIE: an intended repair can be missed, or another component can regress.
// There is no partial credit at the serving boundary.
fn compare(before: u8, want: u8, got: u8, trace: &mut Vec<String>) -> io::Result<()> {
    let expected = before ^ want;
    let observed = before ^ got;
    let missed = expected & !observed;
    let extra = observed & !expected;
    trace.push(format!("SIE before={before:04b} want={want:04b} got={got:04b} missed={missed:04b} extra={extra:04b}"));
    if missed != 0 || extra != 0 || got != 0 {
        return Err(invalid(&format!(
            "verification stopped: missed={missed:04b} extra={extra:04b}"
        )));
    }
    Ok(())
}
impl Store {
    pub fn open(root: &Path, pin: &str) -> io::Result<Self> {
        directory(root)?;
        let root = root.canonicalize()?;
        let p = root.join("LOCK");
        regular(&p)?;
        let f = OpenOptions::new().read(true).write(true).open(p)?;
        f.try_lock().map_err(io::Error::from)?;
        let hashes = validate_pin(&root, pin)?;
        Ok(Self {
            root,
            pin: pin.to_owned(),
            hashes,
            _lease: f,
            gate: std::sync::Mutex::new(()),
        })
    }
    fn current(&self) -> io::Result<String> {
        validate_pin(&self.root, &self.pin)?;
        let id = read(&self.root.join("ACTIVE"), 9)?;
        if id.len() != 9 || id[0] != b'g' || !id[1..].iter().all(u8::is_ascii_digit) {
            return Err(invalid("invalid ACTIVE pointer"));
        }
        let name = String::from_utf8(id).unwrap();
        directory(&self.root.join(&name))?;
        Ok(name)
    }
    fn valid_file(&self, dir: &str, i: usize) -> Option<Vec<u8>> {
        let d = self.root.join(dir);
        directory(&d).ok()?;
        let bytes = read(&d.join(NAMES[i]), MAX).ok()?;
        (digest(&bytes) == self.hashes[i]).then_some(bytes)
    }
    fn scan(&self, dir: &str) -> Checked {
        std::array::from_fn(|i| self.valid_file(dir, i))
    }
    /// Never modifies the current generation. True means all four pins match.
    pub fn audit(&self) -> io::Result<[bool; 4]> {
        let _guard = self.gate.lock().map_err(|_| invalid("store unavailable"))?;
        let current = self.current()?;
        Ok(self.scan(&current).map(|x| x.is_some()))
    }
    fn stage(&self, data: &CopySet) -> io::Result<Staged> {
        for n in 1..MAX_GEN {
            let name = format!("g{n:08}");
            let d = self.root.join(&name);
            match fs::create_dir(&d) {
                Ok(()) => {
                    write_set(&d, data)?;
                    return Ok(Staged { name });
                }
                Err(e) if e.kind() == ErrorKind::AlreadyExists => continue,
                Err(e) => return Err(e),
            }
        }
        Err(invalid(
            "generation limit reached; archive and re-enroll a reviewed release",
        ))
    }
    fn verify(&self, stage: Staged, before: u8, trace: &mut Vec<String>) -> io::Result<Verified> {
        let got = self.scan(&stage.name);
        compare(before, 0, bad_mask(&got), trace)?;
        Ok(Verified {
            name: stage.name,
            data: complete(got)?,
        })
    }
    // No unverified staging directory is accepted here. The previous generation
    // remains for inspection. A single pointer is changed, not four live paths.
    fn publish(
        &self,
        old: &str,
        verified: Verified,
        trace: &mut Vec<String>,
    ) -> io::Result<CopySet> {
        let tmp = self.root.join(format!("{}.next", verified.name));
        put(&tmp, verified.name.as_bytes())?;
        if self.current()? != old || read(&tmp, 9)? != verified.name.as_bytes() {
            return Err(invalid("generation changed before commit"));
        }
        fs::rename(tmp, self.root.join("ACTIVE"))?;
        let now = self.current()?;
        if now != verified.name {
            return Err(invalid("unexpected generation after commit"));
        }
        let got = self.scan(&now);
        compare(0, 0, bad_mask(&got), trace)?;
        let final_data = complete(got)?;
        if final_data != verified.data {
            return Err(invalid("generation changed during commit"));
        }
        trace.push(format!("READY {old} -> {now} verified=4/4"));
        Ok(final_data)
    }
    pub fn tick(&self) -> io::Result<Outcome> {
        self.run(|_| {})
    }
    fn run<F: FnOnce(&Path)>(&self, before_check: F) -> io::Result<Outcome> {
        let _guard = self.gate.lock().map_err(|_| invalid("store unavailable"))?;
        let old = self.current()?;
        let mut live = self.scan(&old);
        let damage = bad_mask(&live);
        if damage == 0 {
            return Ok(Outcome {
                data: Some(complete(live)?),
                probes: 0,
                route: ['='; 4],
                trace: vec![format!("READY {old} verified=4/4")],
            });
        }
        let mut trace = vec![format!("WITHHOLD {old} damage={damage:04b}")];
        let mut plan =
            planner::select(damage, |k, i| self.valid_file(["A", "B"][k], i), &mut trace);
        let data = if plan.found {
            for (i, dst) in live.iter_mut().enumerate() {
                if dst.is_none() {
                    *dst = plan.bytes[i].take();
                }
            }
            let stage = self.stage(&complete(live)?)?;
            before_check(&self.root.join(&stage.name));
            let ready = self.verify(stage, damage, &mut trace)?;
            Some(self.publish(&old, ready, &mut trace)?)
        } else {
            None
        };
        Ok(Outcome {
            data,
            probes: plan.probes,
            route: plan.route,
            trace,
        })
    }
}
#[cfg(test)]
mod tests;
