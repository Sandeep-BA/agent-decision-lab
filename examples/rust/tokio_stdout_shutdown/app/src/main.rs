// Author: Sandeep Belgavi. Does shutdown() on tokio's stdout wait for the write? One mode per run.
use std::time::Instant;
use tokio::io::AsyncWriteExt;

#[tokio::main]
async fn main() {
    let mode = std::env::args().nth(1).unwrap_or_default();
    let lines: usize = std::env::args().nth(2).and_then(|s| s.parse().ok()).unwrap_or(1);
    let report = "CASE-2801 refund approved\n".repeat(lines);
    let mut out = tokio::io::stdout();
    let start = Instant::now();
    if let Err(e) = out.write_all(report.as_bytes()).await {
        eprintln!("write error {:?}", e.kind());
        return;
    }
    let result = match mode.as_str() {
        "shutdown_exit" | "shutdown_return" => out.shutdown().await,
        "flush_exit" => out.flush().await,
        _ => Ok(()), // drop_exit, drop_return
    };
    let waited = start.elapsed().as_millis();
    match result {
        Ok(()) => eprintln!("ok after {waited} ms"),
        Err(e) => eprintln!("error {:?}", e.kind()),
    }
    if mode.ends_with("_exit") {
        std::process::exit(0);
    }
}
