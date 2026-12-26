/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

// Compiled alongside the actual process_local.rs from each stage by native.py.
use std::process::Command;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::time::{Duration, Instant};

use ipc_channel::ipc::{self, IpcOneShotServer, IpcReceiverSet, IpcSender};

static DESTROYED: AtomicUsize = AtomicUsize::new(0);

struct Probe(Vec<u8>);

impl Drop for Probe {
    fn drop(&mut self) {
        DESTROYED.fetch_add(1, Ordering::SeqCst);
    }
}

fn payload(size: usize) -> ProcessLocal {
    ProcessLocal::new(Probe(vec![17; size]))
}

fn check(value: &ProcessLocal, size: usize) {
    assert!(value.get::<String>().is_none());
    assert_eq!(value.get::<Probe>().unwrap().0, vec![17; size]);
}

fn released(total: usize) {
    let deadline = Instant::now() + Duration::from_secs(2);
    while Instant::now() < deadline {
        if DESTROYED.load(Ordering::SeqCst) == total && registered() == 0 {
            return;
        }
        std::thread::sleep(Duration::from_millis(2));
    }
    panic!(
        "expected {total} drops, saw {} drops and {} registry entries",
        DESTROYED.load(Ordering::SeqCst),
        registered()
    );
}

// Fail only after the transport has visited the first field.
#[derive(Deserialize)]
struct Fail;

impl Serialize for Fail {
    fn serialize<S: Serializer>(&self, _: S) -> Result<S::Ok, S::Error> {
        Err(serde::ser::Error::custom("deliberate encode failure"))
    }
}

#[derive(Deserialize)]
struct Panic;

impl Serialize for Panic {
    fn serialize<S: Serializer>(&self, _: S) -> Result<S::Ok, S::Error> {
        panic!("deliberate encode panic")
    }
}

#[derive(Deserialize)]
struct Nested(ProcessLocal, u8);

impl Serialize for Nested {
    fn serialize<S: Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        use serde::ser::SerializeTuple;
        let mut tuple = serializer.serialize_tuple(2)?;
        tuple.serialize_element(&self.0)?;
        // Send and receive while an outer serialization already owns attachments.
        let (sender, receiver) = ipc::channel().unwrap();
        sender.send(payload(2)).unwrap();
        check(&receiver.recv().unwrap(), 2);
        tuple.serialize_element(&self.1)?;
        tuple.end()
    }
}

type Delivery = (ProcessLocal, Vec<IpcSender<ProcessLocal>>);

fn forward(name: String, mode: &str) {
    let (tx, rx) = ipc::channel::<Delivery>().unwrap();
    IpcSender::connect(name).unwrap().send(tx).unwrap();
    let (value, receivers) = rx.recv().unwrap();
    assert!(value.get::<Probe>().is_none());
    if mode == "disconnect" {
        // No Rust destructors get to run in this process.
        std::process::exit(0);
    }
    let value = broadcast(value, receivers.len());
    let sent = receivers
        .into_iter()
        .filter(|tx| tx.send(value.clone()).is_ok())
        .count();
    assert_eq!(
        sent,
        match mode {
            "zero" => 0,
            "partial" => 1,
            "broadcast" | "discard_copy" => 2,
            _ => unreachable!(),
        }
    );
}

fn relay(mode: &str) {
    let (server, name) = IpcOneShotServer::<IpcSender<Delivery>>::new().unwrap();
    let mut child = Command::new(std::env::current_exe().unwrap())
        .args(["forward", &name, mode])
        .spawn()
        .unwrap();
    let (_, outgoing) = server.accept().unwrap();
    let (first, first_rx) = ipc::channel().unwrap();
    let (second, second_rx) = ipc::channel().unwrap();
    let mut last = Some(second_rx);
    let recipients = match mode {
        "zero" | "disconnect" => Vec::new(),
        "partial" => {
            drop(last.take());
            vec![first, second]
        }
        _ => vec![first, second],
    };
    outgoing.send((payload(1024), recipients)).unwrap();
    assert!(child.wait().unwrap().success());
    if !matches!(mode, "zero" | "disconnect") {
        let first = first_rx.recv().unwrap();
        check(&first, 1024);
        drop(first);
        if mode == "broadcast" {
            std::thread::sleep(Duration::from_millis(40));
            check(&last.take().unwrap().recv().unwrap(), 1024);
        }
    }
    drop(last);
    released(1);
}

fn main() {
    let mut args = std::env::args().skip(1);
    let mode = args.next().unwrap();
    match mode.as_str() {
        "forward" => return forward(args.next().unwrap(), &args.next().unwrap()),
        "zero" | "partial" | "discard_copy" | "broadcast" | "disconnect" => relay(&mode),
        "postcard" => {
            let result = postcard::to_stdvec(&payload(1));
            let rejected = result.is_err();
            drop(result);
            released(1);
            assert!(rejected);
        }
        "panic" => {
            let (sender, _receiver) = ipc::channel().unwrap();
            let failed = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
                let _ = sender.send((payload(1), Panic));
            }));
            assert!(failed.is_err());
            released(1);
            let (retry, receiver) = ipc::channel().unwrap();
            retry.send(payload(1)).unwrap();
            check(&receiver.recv().unwrap(), 1);
            released(2);
        }
        "nested" => {
            let (sender, receiver) = ipc::channel().unwrap();
            sender.send(Nested(payload(1), 9)).unwrap();
            let received = receiver.recv().unwrap();
            check(&received.0, 1);
            assert_eq!(received.1, 9);
            drop(received);
            released(2);
        }
        "codec" => {
            let (tx, _rx) = ipc::channel().unwrap();
            assert!(tx.send((payload(1), Fail)).is_err());
            released(1);
            let (retry, rx) = ipc::channel().unwrap();
            retry.send(payload(1)).unwrap();
            check(&rx.recv().unwrap(), 1);
            released(2);
        }
        "opaque" | "decode_error" => {
            let (tx, rx) = ipc::channel().unwrap();
            let mut set = IpcReceiverSet::new().unwrap();
            set.add(rx).unwrap();
            tx.send((payload(1),)).unwrap();
            for result in set.select().unwrap() {
                if let ipc::IpcSelectionResult::MessageReceived(_, message) = result {
                    if mode == "decode_error" {
                        assert!(message.to::<(ProcessLocal, u64)>().is_err());
                    }
                }
            }
            released(1);
        }
        "send_failure" | "queue_discard" | "delivery" => {
            for i in 0..32 {
                let size = [0, 1, 1024, 65536][i % 4];
                let (tx, rx) = ipc::channel().unwrap();
                match mode.as_str() {
                    "send_failure" => {
                        drop(rx);
                        assert!(tx.send(payload(size)).is_err());
                    }
                    "queue_discard" => {
                        tx.send(payload(size)).unwrap();
                        drop(rx);
                    }
                    _ => {
                        tx.send(payload(size)).unwrap();
                        if i == 0 {
                            std::thread::sleep(Duration::from_millis(40));
                        }
                        let received = rx.recv().unwrap();
                        let copy = received.clone();
                        drop(received);
                        check(&copy, size);
                    }
                }
                released(i + 1);
            }
        }
        "batch" => {
            let (tx, rx) = ipc::channel().unwrap();
            tx.send((0..256).map(payload).collect::<Vec<_>>()).unwrap();
            for (size, value) in rx.recv().unwrap().iter().enumerate() {
                check(value, size);
            }
            released(256);
        }
        "shutdown" => {
            let local = payload(1);
            let pending = local.clone();
            let (tx, rx) = ipc::channel().unwrap();
            {
                let reader = local.get::<Probe>().unwrap();
                tx.send(payload(1)).unwrap();
                shutdown();
                shutdown();
                assert!(pending.get::<Probe>().is_none());
                assert_eq!(reader.0, vec![17]);
                assert_eq!(DESTROYED.load(Ordering::SeqCst), 1);
            }
            drop(local);
            released(2);
            drop(rx);
            drop(pending);
            drop(payload(0));
            released(3);
        }
        _ => panic!("unknown case"),
    }
    println!(
        "drops={} registry={}",
        DESTROYED.load(Ordering::SeqCst),
        registered()
    );
}
