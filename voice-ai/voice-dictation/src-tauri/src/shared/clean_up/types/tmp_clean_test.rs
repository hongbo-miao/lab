use super::Cleaner;

#[test]
fn compare() {
    let started = std::time::Instant::now();
    let mut cleaner = Cleaner::load(std::env::var("MODEL").unwrap().as_ref()).unwrap();
    eprintln!("LOAD {:?}", started.elapsed());
    let _ = &mut cleaner;
    for text in std::fs::read_to_string(std::env::var("TEXTS").unwrap()).unwrap().lines() {
        let mut times = Vec::new();
        let mut cleaned = String::new();
        for _ in 0..std::env::var("ROUNDS").map_or(1, |rounds| rounds.parse().unwrap()) {
            let started = std::time::Instant::now();
            cleaned = cleaner.clean(text).unwrap_or_else(|error| error.to_string());
            times.push(started.elapsed().as_millis());
        }
        times.sort_unstable();
        eprintln!("TIME {}\nTEXT {cleaned}", times[times.len() / 2]);
    }
}
