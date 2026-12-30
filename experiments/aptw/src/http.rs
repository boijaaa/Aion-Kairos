//! Loopback-only, one request per connection. Files are never reopened by URL.
use crate::{Store, NAMES};
use std::io::{self, ErrorKind, Read, Write};
use std::net::{Ipv4Addr, TcpListener, TcpStream};
use std::time::{Duration, Instant};

const MAX_HEAD: usize = 8192;
const SECOND: Duration = Duration::from_secs(1);
type Snapshot = [Vec<u8>; 4];

// A slow peer cannot renew a timeout by sending just one more byte.
fn remaining(deadline: Instant) -> io::Result<Duration> {
    let left = deadline.saturating_duration_since(Instant::now());
    if left.is_zero() {
        return Err(ErrorKind::TimedOut.into());
    }
    Ok(left)
}

fn read_head<'a>(socket: &mut TcpStream, buf: &'a mut [u8]) -> io::Result<Option<&'a [u8]>> {
    let deadline = Instant::now() + SECOND;
    let mut used: usize = 0;
    while used < buf.len() {
        socket.set_read_timeout(Some(remaining(deadline)?))?;
        let start = used.saturating_sub(3);
        let n = socket.read(&mut buf[used..])?;
        if n == 0 {
            return Err(ErrorKind::UnexpectedEof.into());
        }
        used += n;
        if let Some(i) = buf[start..used].windows(4).position(|w| w == b"\r\n\r\n") {
            return Ok(Some(&buf[..start + i + 4]));
        }
    }
    Ok(None)
}

fn response<'a>(head: Option<&[u8]>, files: Option<&'a Snapshot>) -> (&'static str, &'a [u8]) {
    let Some(files) = files else {
        return ("503 Service Unavailable", b"Unavailable\n");
    };
    let Some(head) = head else {
        return (
            "431 Request Header Fields Too Large",
            b"Headers too large\n",
        );
    };
    let line = std::str::from_utf8(head)
        .ok()
        .and_then(|s| s.split_once("\r\n"))
        .map(|p| p.0);
    let mut words = line.unwrap_or_default().split(' ');
    let (Some(method), Some(path), Some("HTTP/1.0" | "HTTP/1.1"), None) =
        (words.next(), words.next(), words.next(), words.next())
    else {
        return ("400 Bad Request", b"Bad request\n");
    };
    if method != "GET" {
        return ("405 Method Not Allowed", b"GET only\n");
    }
    match path {
        "/" => ("200 OK", &files[0]),
        "/health" => ("200 OK", b"OK\n"),
        _ => match NAMES
            .iter()
            .position(|name| path.strip_prefix('/') == Some(*name))
        {
            Some(i) => ("200 OK", &files[i]),
            None => ("404 Not Found", b"Not found\n"),
        },
    }
}

fn observe(store: &Store, warned: &mut Option<Instant>) -> Option<Snapshot> {
    let result = store.tick();
    if let Ok(out) = &result {
        if out.data.is_some() {
            let resumed = warned.take().is_some();
            if resumed || out.probes > 0 {
                for line in &out.trace {
                    eprintln!("APTW: {line}");
                }
            }
            return result.ok()?.data;
        }
    }
    if warned.is_none_or(|t| t.elapsed() >= SECOND * 30) {
        match result {
            Ok(out) => {
                for line in out.trace {
                    eprintln!("APTW: {line}");
                }
                eprintln!("APTW: verified snapshot unavailable, returning 503");
            }
            Err(e) => eprintln!("APTW: check failed, returning 503 ({e})"),
        }
        *warned = Some(Instant::now());
    }
    None
}

fn handle(mut socket: TcpStream, store: &Store, warned: &mut Option<Instant>) -> io::Result<()> {
    socket.set_nonblocking(false)?;
    let mut buf = [0; MAX_HEAD];
    let head = read_head(&mut socket, &mut buf)?;
    let files = observe(store, warned);
    let (status, body) = response(head, files.as_ref());
    let allow = if status.starts_with("405") {
        "Allow: GET\r\n"
    } else {
        ""
    };
    let header = format!(
        "HTTP/1.1 {status}\r\nContent-Type: text/plain; charset=utf-8\r\n\
         Content-Length: {}\r\nCache-Control: no-store\r\nX-Content-Type-Options: nosniff\r\n\
         Cross-Origin-Resource-Policy: same-origin\r\n{allow}Connection: close\r\n\r\n",
        body.len()
    );
    let deadline = Instant::now() + SECOND;
    for mut part in [header.as_bytes(), body] {
        while !part.is_empty() {
            socket.set_write_timeout(Some(remaining(deadline)?))?;
            let n = socket.write(part)?;
            if n == 0 {
                return Err(ErrorKind::WriteZero.into());
            }
            part = &part[n..];
        }
    }
    Ok(())
}

pub fn serve(store: &Store, port: u16) -> io::Result<()> {
    let listener = TcpListener::bind((Ipv4Addr::LOCALHOST, port))?;
    listener.set_nonblocking(true)?;
    writeln!(io::stdout(), "LISTEN http://{}/", listener.local_addr()?)?;
    io::stdout().flush()?;
    let mut warned = None;
    let mut last = Instant::now();
    loop {
        if last.elapsed() >= SECOND {
            let _ = observe(store, &mut warned);
            last = Instant::now();
        }
        match listener.accept() {
            Ok((socket, _)) => {
                if handle(socket, store, &mut warned).is_ok() {
                    last = Instant::now();
                }
            }
            Err(e) if e.kind() == ErrorKind::WouldBlock => {
                std::thread::sleep(Duration::from_millis(20));
            }
            Err(e)
                if matches!(
                    e.kind(),
                    ErrorKind::Interrupted
                        | ErrorKind::ConnectionAborted
                        | ErrorKind::ConnectionReset
                ) =>
            {
                continue
            }
            Err(e) => return Err(e),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn unavailable_takes_priority_over_every_route() {
        for path in ["/", "/health", "/unknown"] {
            let request = format!("GET {path} HTTP/1.1\r\n\r\n");
            assert_eq!(
                response(Some(request.as_bytes()), None).0,
                "503 Service Unavailable"
            );
        }
    }

    #[test]
    fn exact_get_routes_only() {
        let files = NAMES.map(|name| name.as_bytes().to_vec());
        let get = |r: &str| response(Some(r.as_bytes()), Some(&files));
        assert_eq!(get("GET / HTTP/1.1\r\n\r\n").1, b"index.txt");
        assert_eq!(get("GET /health HTTP/1.0\r\n\r\n").1, b"OK\n");
        for name in NAMES {
            assert_eq!(
                get(&format!("GET /{name} HTTP/1.1\r\n\r\n")).1,
                name.as_bytes()
            );
        }
        assert_eq!(get("GET /other HTTP/1.1\r\n\r\n").0, "404 Not Found");
        assert_eq!(get("POST / HTTP/1.1\r\n\r\n").0, "405 Method Not Allowed");
        assert_eq!(get("GET /\r\n\r\n").0, "400 Bad Request");
        assert!(response(None, Some(&files)).0.starts_with("431"));
    }
}
