// Same workloads as bench/main.blood. Prints TSV: name, median_ns, min_ns, checksum.
use std::collections::HashMap;
use std::hint::black_box;
use std::io::Write;
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::Instant;

const RUNS: usize = 5;

fn next(x: u64) -> u64 {
    x.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407)
}

fn sieve(n: u64) -> u64 {
    let n = n as usize;
    let mut composite = vec![false; n + 1];
    let mut count = 0;
    for i in 2..=n {
        if !composite[i] {
            count += 1;
            let mut j = i * i;
            while j <= n {
                composite[j] = true;
                j += i;
            }
        }
    }
    count
}

fn matmul(n: u64) -> u64 {
    let n = n as usize;
    let mut a = vec![0.0f64; n * n];
    let mut b = vec![0.0f64; n * n];
    let mut c = vec![0.0f64; n * n];
    for i in 0..n * n {
        a[i] = (i % 7) as f64;
        b[i] = (i % 5) as f64;
    }
    for i in 0..n {
        for k in 0..n {
            let x = a[i * n + k];
            for j in 0..n {
                c[i * n + j] += x * b[k * n + j];
            }
        }
    }
    let mut sum = 0.0;
    for x in &c {
        sum += x;
    }
    sum as u64
}

fn random(n: u64) -> Vec<u64> {
    let mut v = Vec::with_capacity(n as usize);
    let mut x = 42;
    for _ in 0..n {
        x = next(x);
        v.push(x >> 20);
    }
    v
}

fn sort_stable(n: u64) -> u64 {
    let mut v = random(n);
    v.sort();
    v[0] ^ v[v.len() / 2] ^ v[v.len() - 1]
}

fn sort_unstable(n: u64) -> u64 {
    let mut v = random(n);
    v.sort_unstable();
    v[0] ^ v[v.len() / 2] ^ v[v.len() - 1]
}

fn map_count(n: u64) -> u64 {
    let mut m: HashMap<u64, u64> = HashMap::new();
    let mut x = 42;
    for _ in 0..n {
        x = next(x);
        let key = (x >> 33) % 100000;
        let old = m.get(&key).copied().unwrap_or(0);
        m.insert(key, old + 1);
    }
    m.len() as u64 * 1000 + m.get(&7).copied().unwrap_or(0)
}

fn text(n: u64) -> u64 {
    let mut out: Vec<u8> = Vec::new();
    for i in 0..n {
        writeln!(out, "{i}").unwrap();
    }
    let mut lines = 0u64;
    for &b in &out {
        if b == b'\n' {
            lines += 1;
        }
    }
    out.len() as u64 + lines
}

fn collatz(block: u64) -> u64 {
    let mut steps = 0;
    for i in 1..=1000 {
        let mut x = block * 1000 + i;
        while x != 1 {
            x = if x % 2 == 0 { x / 2 } else { 3 * x + 1 };
            steps += 1;
        }
    }
    steps
}

fn collatz_serial(blocks: u64) -> u64 {
    let mut sum = 0;
    for b in 0..blocks {
        sum += collatz(b);
    }
    sum
}

const WIDTH: u64 = 640;
const HEIGHT: u64 = 360;

fn distance(x: f32, y: f32, z: f32) -> f32 {
    let mut d = y + 1.0;
    for i in 0..3u64 {
        let dx = x - (i as f32 - 1.0) * 2.0;
        let dz = z - 6.0;
        d = d.min((dx * dx + y * y + dz * dz).sqrt() - 1.0);
    }
    d
}

fn march_row(row: u64) -> u64 {
    let mut sum = 0;
    let v = 0.5 - row as f32 / HEIGHT as f32;
    for col in 0..WIDTH {
        let u = (col as f32 / WIDTH as f32 - 0.5) * 16.0 / 9.0;
        let inv = 1.0 / (u * u + v * v + 1.0).sqrt();
        let mut t = 0.0f32;
        let mut steps = 0u64;
        while steps < 96 {
            let d = distance(u * inv * t, v * inv * t, inv * t);
            if d < 0.001 || t > 40.0 {
                break;
            }
            t += d;
            steps += 1;
        }
        let shade = (255.0 / (1.0 + t * 0.2)) as u64;
        sum += shade * (col + 1);
    }
    sum
}

fn march_serial(rows: u64) -> u64 {
    let mut sum = 0;
    for r in 0..rows {
        sum += march_row(r) * (r + 1);
    }
    sum
}

/// Sums `work(i)` for i in 0..n on every core, handing out 8 items at a time.
fn parallel(n: u64, work: impl Fn(u64) -> u64 + Sync) -> u64 {
    let cursor = AtomicU64::new(0);
    let sum = AtomicU64::new(0);
    let threads = std::thread::available_parallelism().unwrap().get();
    std::thread::scope(|s| {
        for _ in 0..threads {
            s.spawn(|| loop {
                let start = cursor.fetch_add(8, Ordering::Relaxed);
                if start >= n {
                    break;
                }
                for b in start..(start + 8).min(n) {
                    sum.fetch_add(work(b), Ordering::Relaxed);
                }
            });
        }
    });
    sum.into_inner()
}

fn measure(name: &str, run: impl Fn() -> u64) {
    let sum = black_box(run());
    let mut times = Vec::new();
    for _ in 0..RUNS {
        let start = Instant::now();
        let got = black_box(run());
        times.push(start.elapsed().as_nanos());
        assert_eq!(got, sum);
    }
    times.sort();
    println!("{name}\t{}\t{}\t{sum}", times[RUNS / 2], times[0]);
}

fn main() {
    measure("sieve_5m", || sieve(black_box(5_000_000)));
    measure("matmul_300", || matmul(black_box(300)));
    measure("sort_stable_1m", || sort_stable(black_box(1_000_000)));
    measure("sort_unstable_1m", || sort_unstable(black_box(1_000_000)));
    measure("map_1m", || map_count(black_box(1_000_000)));
    measure("text_1m", || text(black_box(1_000_000)));
    measure("collatz_serial", || collatz_serial(black_box(1000)));
    measure("raymarch_serial", || march_serial(black_box(HEIGHT)));
    measure("collatz_parallel", || parallel(black_box(1000), collatz));
    measure("raymarch_parallel", || parallel(black_box(HEIGHT), |r| march_row(r) * (r + 1)));
}
