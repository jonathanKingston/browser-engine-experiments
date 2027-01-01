// Times messages of many sizes on a set of receivers, which is how the browser gets them from pages.
// As examples/longmessages.rs in ipc-channel: cargo run --release --example longmessages
use std::thread;
use std::time::Instant;

use ipc_channel::ipc::{self, IpcReceiverSet, IpcSelectionResult};

fn main() {
    for (size, count) in [
        (100, 40_000),
        (100_000, 4_000),
        (300_000, 1_500),
        (1_000_000, 500),
        (4_000_000, 150),
        (6_000_000, 100),
        (20_000_000, 40),
        (100_000_000, 10),
    ] {
        let (sender, receiver) = ipc::channel::<String>().unwrap();
        let mut set = IpcReceiverSet::new().unwrap();
        set.add_opaque(receiver.to_opaque()).unwrap();
        let data = "x".repeat(size);
        let start = Instant::now();
        let thread = thread::spawn(move || {
            for _ in 0..count {
                sender.send(data.clone()).unwrap();
            }
        });
        let mut received = 0;
        while received < count {
            for result in set.select().unwrap() {
                if let IpcSelectionResult::MessageReceived(..) = result {
                    received += 1;
                }
            }
        }
        let time = start.elapsed();
        thread.join().unwrap();
        println!("{size} {:.3}", time.as_secs_f64() * 1e6 / count as f64);
    }
}
