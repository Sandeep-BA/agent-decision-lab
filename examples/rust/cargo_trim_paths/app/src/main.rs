// Author: Sandeep Belgavi. A small program whose panics, macros and dependency code all carry source paths.
fn lookup(id: &str) -> usize {
    let cases = ["CASE-2601", "CASE-2602"];
    cases.iter().position(|c| *c == id).expect("unknown case")
}

fn main() {
    let id = std::env::args().nth(1).unwrap_or_else(|| "CASE-2601".into());
    println!("file!() = {}", file!());
    #[cfg(feature = "manifest-dir")]
    println!("env!(CARGO_MANIFEST_DIR) = {}", env!("CARGO_MANIFEST_DIR"));
    println!("schema {}", semver::Version::parse("1.2.3").unwrap());
    println!("{} is at index {}", id, lookup(&id));
}
