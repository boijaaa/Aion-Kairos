use aptw::{init, NAMES};
use std::io::{BufRead, BufReader, Read, Write};
use std::net::TcpStream;
use std::process::{Child, Command, Stdio};
use std::time::Duration;
use std::{env, fs};

struct ChildGuard(Child, std::path::PathBuf);
impl Drop for ChildGuard {
    fn drop(&mut self) {
        let _ = self.0.kill();
        let _ = self.0.wait();
        let _ = fs::remove_dir_all(&self.1);
    }
}
#[test]
fn loopback_suppresses_unverified_bytes_and_resumes() {
    let root = env::temp_dir().join(format!("aptw-acceptance-{}", std::process::id()));
    let pin = init(&root, None).unwrap();
    let mut child = ChildGuard(
        Command::new(env!("CARGO_BIN_EXE_aptw"))
            .arg("serve")
            .arg(&root)
            .arg(&pin)
            .arg("0")
            .stdout(Stdio::piped())
            .spawn()
            .unwrap(),
        root.clone(),
    );
    let mut line = String::new();
    BufReader::new(child.0.stdout.take().unwrap())
        .read_line(&mut line)
        .unwrap();
    let addr = line
        .trim()
        .strip_prefix("LISTEN http://")
        .unwrap()
        .strip_suffix('/')
        .unwrap();
    assert!(addr.starts_with("127.0.0.1:"));
    let fetch = |p: &str| {
        let mut client = TcpStream::connect(addr).unwrap();
        client
            .set_read_timeout(Some(Duration::from_secs(4)))
            .unwrap();
        write!(client, "GET {p} HTTP/1.1\r\nHost: localhost\r\n\r\n").unwrap();
        let mut s = String::new();
        client.read_to_string(&mut s).unwrap();
        let (headers, body) = s.split_once("\r\n\r\n").unwrap();
        assert!(headers.contains("Cache-Control: no-store"));
        let status: u16 = headers.split_whitespace().nth(1).unwrap().parse().unwrap();
        println!("GET {p} -> {status} ({} bytes)", body.len());
        (status, body.to_owned())
    };
    let initial = root.join("g00000000");
    let original = fs::read_to_string(initial.join(NAMES[0])).unwrap();
    assert_eq!(fetch("/"), (200, original.clone()));
    for dir in ["A", "B", "g00000000"] {
        fs::write(root.join(dir).join(NAMES[0]), b"not-approved").unwrap();
    }
    assert_eq!(fetch("/"), (503, "Unavailable\n".into()));
    assert_eq!(fetch("/health").0, 503);
    assert_eq!(fetch("/contact.txt").0, 503);
    fs::write(root.join("B").join(NAMES[0]), original.as_bytes()).unwrap();
    assert_eq!(fetch("/"), (200, original.clone()));
    assert_eq!(fetch("/health"), (200, "OK\n".into()));
    assert_eq!(fetch("/MANIFEST").0, 404);
    let id = fs::read_to_string(root.join("ACTIVE")).unwrap();
    assert_ne!(id, "g00000000");
    assert_eq!(
        fs::read_to_string(root.join(&id).join(NAMES[0])).unwrap(),
        original
    );
    assert_eq!(fs::read(initial.join(NAMES[0])).unwrap(), b"not-approved");
    let status = root.join(&id).join(NAMES[2]);
    let bytes = fs::read(&status).unwrap();
    fs::remove_file(&status).unwrap();
    // No HTTP activity. The background check must repair this on its own.
    let mut next = id.clone();
    for _ in 0..60 {
        std::thread::sleep(Duration::from_millis(50));
        next = fs::read_to_string(root.join("ACTIVE")).unwrap();
        if next != id {
            break;
        }
    }
    assert_ne!(next, id);
    assert_eq!(fs::read(root.join(&next).join(NAMES[2])).unwrap(), bytes);
    println!("idle repair {id} -> {next} confirmed on disk");
}
