#![forbid(unsafe_code)]
use aptw::{http, init, Outcome, Store, NAMES};
use std::io::{self, ErrorKind};
use std::path::Path;
use std::process::ExitCode;
use std::{env, fs};

fn show(out: &Outcome) {
    for row in &out.trace {
        println!("{row}");
    }
    println!(
        "probes={} route={}\n",
        out.probes,
        out.route.iter().collect::<String>()
    );
}
fn ensure(ok: bool) -> io::Result<()> {
    if !ok {
        return Err(io::Error::other("demo check failed"));
    }
    Ok(())
}
fn demo() -> io::Result<()> {
    // No user-selected path may be used for fault injection.
    let id = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map_err(io::Error::other)?
        .as_nanos();
    let root = env::temp_dir().join(format!("aptw-demo-{}-{id}", std::process::id()));
    let pin = init(&root, None)?;
    let result = (|| {
        let s = Store::open(&root, &pin)?;
        let original = s
            .tick()?
            .data
            .ok_or_else(|| io::Error::other("initial verification failed"))?;
        println!("1. 通常配信。4ファイルを確認しました。");
        let live = root.join("g00000000");
        for d in [
            live.join(NAMES[0]),
            live.join(NAMES[1]),
            root.join("A").join(NAMES[0]),
            root.join("B").join(NAMES[1]),
        ] {
            fs::write(d, b"changed")?;
        }
        println!("2. 現用の2個が破損。AとBも別々の箇所で破損しています。");
        let r = s.tick()?;
        show(&r);
        ensure(r.data.as_ref() == Some(&original) && r.route == ['B', 'A', '=', '='])?;
        let current = fs::read_to_string(root.join("ACTIVE"))?;
        for d in [current.as_str(), "A", "B"] {
            fs::remove_file(root.join(d).join(NAMES[2]))?;
        }
        println!("3. 同じ1個が3か所とも欠落。配信を保留します。");
        let r = s.tick()?;
        show(&r);
        ensure(r.data.is_none() && fs::read_to_string(root.join("ACTIVE"))? == current)?;
        println!("4. 管理者がBに承認済みの1個を戻すと、次の検査で再開します。");
        fs::write(root.join("B").join(NAMES[2]), &original[2])?;
        let r = s.tick()?;
        show(&r);
        ensure(r.data.as_ref() == Some(&original))?;
        println!("PASS 配信内容は登録時の全バイトと一致しました。");
        Ok(())
    })();
    let cleanup = fs::remove_dir_all(&root);
    result.and(cleanup)
}
fn run() -> io::Result<bool> {
    let a: Vec<String> = env::args().skip(1).collect();
    match a.first().map(String::as_str) {
        None | Some("demo") if a.len() <= 1 => demo()?,
        Some("init") if (2..=3).contains(&a.len()) => {
            let pin = init(Path::new(&a[1]), a.get(2).map(Path::new))?;
            println!("{pin}");
        }
        Some(cmd @ ("audit" | "recover" | "serve"))
            if a.len() == 3 || (cmd == "serve" && a.len() == 4) =>
        {
            let store = Store::open(Path::new(&a[1]), &a[2])?;
            match cmd {
                "audit" => {
                    let observed = store.audit()?;
                    for (name, good) in NAMES.into_iter().zip(observed) {
                        println!("{name} {}", if good { "OK" } else { "INVALID" });
                    }
                    return Ok(observed.into_iter().all(|b| b));
                }
                "recover" => {
                    let r = store.tick()?;
                    show(&r);
                    return Ok(r.data.is_some());
                }
                _ => {
                    let port = a.get(3).map_or(Ok(0), |s| s.parse::<u16>()).map_err(|_| {
                        io::Error::new(ErrorKind::InvalidInput, "port must be 0..65535")
                    })?;
                    http::serve(&store, port)?;
                }
            }
        }
        _ => return Err(io::Error::new(
            ErrorKind::InvalidInput,
            "aptw demo | init DIR [SEED] | audit DIR PIN | recover DIR PIN | serve DIR PIN [PORT]",
        )),
    }
    Ok(true)
}
fn main() -> ExitCode {
    match run() {
        Ok(true) => ExitCode::SUCCESS,
        Ok(false) => ExitCode::from(2),
        Err(e) => {
            eprintln!("APTW stopped: {e}");
            ExitCode::FAILURE
        }
    }
}
