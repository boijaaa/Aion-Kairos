use super::*;
use std::sync::atomic::{AtomicUsize, Ordering};
struct Case {
    root: PathBuf,
    pin: String,
}
impl Case {
    fn new() -> Self {
        static NEXT: AtomicUsize = AtomicUsize::new(0);
        let root = std::env::temp_dir().join(format!(
            "aptw-unit-{}-{}",
            std::process::id(),
            NEXT.fetch_add(1, Ordering::Relaxed)
        ));
        let pin = init(&root, None).unwrap();
        Self { root, pin }
    }
    fn open(&self) -> Store {
        Store::open(&self.root, &self.pin).unwrap()
    }
    fn path(&self, dir: &str, i: usize) -> PathBuf {
        self.root.join(dir).join(NAMES[i])
    }
    fn active(&self) -> String {
        fs::read_to_string(self.root.join("ACTIVE")).unwrap()
    }
}
impl Drop for Case {
    fn drop(&mut self) {
        fs::remove_dir_all(&self.root).unwrap();
    }
}
#[test]
fn read_only_audit_and_clean_idempotence() {
    let t = Case::new();
    let s = t.open();
    assert!(init(&t.root, None).is_err());
    assert_eq!(s.tick().unwrap().probes, 0);
    assert_eq!(s.tick().unwrap().probes, 0);
    assert_eq!(t.active(), INITIAL);
    fs::remove_file(t.path(INITIAL, 1)).unwrap();
    assert_eq!(s.audit().unwrap(), [true, false, true, true]);
    assert!(!t.path(INITIAL, 1).exists());
    assert_eq!(t.active(), INITIAL);
}
#[test]
fn no_second_supervisor() {
    let t = Case::new();
    let s = t.open();
    assert!(Store::open(&t.root, &t.pin).is_err());
    drop(s);
    assert!(Store::open(&t.root, &t.pin).is_ok());
}
#[test]
fn external_anchor_and_manifest_rechecked() {
    let t = Case::new();
    assert!(Store::open(&t.root, "invalid").is_err());
    let s = t.open();
    fs::write(t.root.join("MANIFEST"), b"modified").unwrap();
    assert!(s.tick().is_err());
    assert_eq!(t.active(), INITIAL);
}
#[test]
fn last_byte_can_invalidate_all_sources_then_recover() {
    let t = Case::new();
    let s = t.open();
    let orig = fs::read(t.path(INITIAL, 3)).unwrap();
    let mut raw = orig.clone();
    *raw.last_mut().unwrap() ^= 1;
    for d in [INITIAL, "A", "B"] {
        fs::write(t.path(d, 3), &raw).unwrap();
    }
    for _ in 0..3 {
        assert!(s.tick().unwrap().data.is_none());
        assert_eq!(t.active(), INITIAL);
        assert!(!t.root.join("g00000001").exists());
    }
    fs::write(t.path("B", 3), &orig).unwrap();
    let out = s.tick().unwrap();
    assert_eq!(out.data.unwrap()[3], orig);
    assert_eq!(out.route, ['=', '=', '=', 'B']);
    assert_eq!(fs::read(t.path(INITIAL, 3)).unwrap(), raw);
}
#[test]
fn detect_a_missed_repair_and_unrelated_regression() {
    let t = Case::new();
    let s = t.open();
    fs::remove_file(t.path(INITIAL, 0)).unwrap();
    let e = s
        .run(|p| {
            fs::write(p.join(NAMES[0]), b"still broken").unwrap();
            fs::write(p.join(NAMES[3]), b"unexpected regression").unwrap();
        })
        .err()
        .unwrap();
    assert!(e.to_string().contains("missed=0001 extra=1000"));
    assert_eq!(t.active(), INITIAL);
    assert!(s.tick().unwrap().data.is_some());
    assert_eq!(t.active(), "g00000002");
}
#[test]
fn stage_is_not_publishable_after_manifest_change() {
    let t = Case::new();
    let s = t.open();
    fs::remove_file(t.path(INITIAL, 1)).unwrap();
    assert!(s
        .run(|_| fs::write(t.root.join("MANIFEST"), b"bad").unwrap())
        .is_err());
    assert_eq!(t.active(), INITIAL);
}
#[test]
fn external_pointer_never_used_as_a_path() {
    let t = Case::new();
    let s = t.open();
    fs::write(t.root.join("ACTIVE"), b"../backup").unwrap();
    assert!(s.tick().is_err());
}
#[test]
fn no_clobber_of_abandoned_generation_or_pointer() {
    let t = Case::new();
    let s = t.open();
    fs::create_dir(t.root.join("g00000001")).unwrap();
    fs::write(t.root.join("g00000002.next"), b"hold").unwrap();
    fs::remove_file(t.path(INITIAL, 1)).unwrap();
    assert!(s.tick().is_err());
    assert_eq!(t.active(), INITIAL);
    assert_eq!(fs::read(t.root.join("g00000002.next")).unwrap(), b"hold");
    assert!(s.tick().unwrap().data.is_some());
    assert_eq!(t.active(), "g00000003");
}
#[test]
fn out_of_capacity_stays_closed() {
    let t = Case::new();
    let s = t.open();
    fs::remove_file(t.path(INITIAL, 0)).unwrap();
    for i in 1..MAX_GEN {
        fs::create_dir(t.root.join(format!("g{i:08}"))).unwrap();
    }
    assert!(s.tick().is_err());
    assert_eq!(t.active(), INITIAL);
}
#[test]
fn one_intact_replica_preferred_over_two() {
    let t = Case::new();
    let s = t.open();
    fs::remove_file(t.path(INITIAL, 0)).unwrap();
    fs::remove_file(t.path(INITIAL, 2)).unwrap();
    fs::remove_file(t.path("A", 2)).unwrap();
    assert_eq!(s.tick().unwrap().route, ['B', '=', 'B', '=']);
}
#[test]
fn seed_contract_and_size_bound() {
    let t = Case::new();
    let seed = t.root.join("A");
    fs::write(t.path("A", 1), "承認済み").unwrap();
    let dst = t.root.join("other");
    let pin = init(&dst, Some(&seed)).unwrap();
    let out = Store::open(&dst, &pin).unwrap().tick().unwrap();
    assert_eq!(out.data.unwrap()[1], "承認済み".as_bytes());
    fs::write(t.path("A", 1), [0xff]).unwrap();
    assert!(init(&t.root.join("bad"), Some(&seed)).is_err());
    fs::write(t.path("A", 1), vec![0; MAX as usize + 1]).unwrap();
    assert!(init(&t.root.join("big"), Some(&seed)).is_err());
}
#[cfg(unix)]
#[test]
fn symlinks_do_not_count_as_backups() {
    let t = Case::new();
    let s = t.open();
    let orig = t.root.join("existing");
    fs::copy(t.path(INITIAL, 0), &orig).unwrap();
    for d in [INITIAL, "A", "B"] {
        fs::remove_file(t.path(d, 0)).unwrap();
        std::os::unix::fs::symlink(&orig, t.path(d, 0)).unwrap();
    }
    assert!(s.tick().unwrap().data.is_none());
    assert_eq!(t.active(), INITIAL);
}

#[test]
fn late_damage_cannot_be_served_after_the_pointer_moves() {
    let t = Case::new();
    let s = t.open();
    let bytes = s.tick().unwrap().data.unwrap();
    let mut trace = vec![];
    let stage = s.stage(&bytes).unwrap();
    let ready = s.verify(stage, 1, &mut trace).unwrap();
    fs::write(t.path(&ready.name, 2), b"late damage").unwrap();
    let err = s.publish(INITIAL, ready, &mut trace).unwrap_err();
    assert!(err.to_string().contains("extra=0100"));
    assert_eq!(t.active(), "g00000001");
    assert_eq!(s.tick().unwrap().data.unwrap(), bytes);
    assert_eq!(t.active(), "g00000002");
}
