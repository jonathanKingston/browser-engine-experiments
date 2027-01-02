//! Host-side test for one runtime.onMessage nonce per execution.
//! Only the fixture host constructs a grant, after check_worker.pinned_script().
//! No worker, page or serialized message can mint a grant or execution handle.

use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct Target {
    profile: u64,
    extension: &'static str,
    registration: u64,
    worker: u64,
}

const ECHO: &str = "worker-lifecycle-fixture";

struct Package<'a> {
    manifest: &'a [u8],
    script: &'a [u8],
}

const PIN: Package<'static> = Package {
    manifest: include_bytes!("worker/manifest.json"),
    script: include_bytes!("worker/echo.js"),
};

#[derive(Debug, PartialEq, Eq)]
struct OnMessage([u8; 16]);

// A fresh allocation identifies each execution even if every Target field
// is reused after uninstall. The bit permits only one dispatch to start.
#[derive(Clone)]
struct Execution(Arc<AtomicBool>);

struct Grant {
    target: Target,
    startup: Option<Execution>,
    pending: Option<OnMessage>,
}

impl Grant {
    fn authorize(target: Target, package: Package, allowed: bool) -> Option<Self> {
        if !allowed
            || target.extension != ECHO
            || package.manifest != PIN.manifest
            || package.script != PIN.script
        {
            return None;
        }
        Some(Self {
            target,
            startup: None,
            pending: None,
        })
    }

    fn queue(&mut self, target: Target, event: OnMessage) -> Option<Execution> {
        if target != self.target || self.startup.is_some() {
            return None;
        }
        let execution = Execution(Arc::new(AtomicBool::new(true)));
        self.startup = Some(execution.clone());
        self.pending = Some(event);
        Some(execution)
    }

    fn ready(&mut self, execution: &Execution) -> Option<Delivery> {
        let current = self.startup.as_ref()?;
        if !Arc::ptr_eq(&current.0, &execution.0) {
            return None;
        }
        Some(Delivery(current.clone(), self.pending.take()?))
    }

    fn stop(&mut self) {
        if let Some(execution) = self.startup.take() {
            execution.0.store(false, Ordering::SeqCst);
        }
        self.pending = None;
    }
}

// Removing the grant from the host revokes even an in-transit delivery.
impl Drop for Grant {
    fn drop(&mut self) {
        self.stop();
    }
}

struct Delivery(Execution, OnMessage);

impl Delivery {
    // Called on the destination thread immediately before invoking the listener.
    // Revocation cannot recall a dispatch that has already claimed the bit.
    fn dispatch(self, destination: &Execution, listener: impl FnOnce(OnMessage)) {
        let Delivery(origin, message) = self;
        if Arc::ptr_eq(&origin.0, &destination.0) && destination.0.swap(false, Ordering::SeqCst) {
            listener(message);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::mpsc::sync_channel;

    const HERE: Target = Target {
        profile: 1,
        extension: ECHO,
        registration: 5,
        worker: 7,
    };
    const MESSAGE: OnMessage = OnMessage([42; 16]);

    fn grant() -> Grant {
        Grant::authorize(HERE, PIN, true).unwrap()
    }

    #[test]
    fn only_pinned_authorized_target() {
        assert!(Grant::authorize(HERE, PIN, false).is_none());
        assert!(
            Grant::authorize(
                HERE,
                Package {
                    manifest: b"",
                    ..PIN
                },
                true
            )
            .is_none()
        );
        assert!(Grant::authorize(HERE, Package { script: b"", ..PIN }, true).is_none());
        let mut host = grant();
        for other in [
            Target { profile: 2, ..HERE },
            Target {
                extension: "other",
                ..HERE
            },
            Target {
                registration: 6,
                ..HERE
            },
            Target { worker: 8, ..HERE },
        ] {
            assert!(host.queue(other, MESSAGE).is_none());
        }
        assert!(host.queue(HERE, MESSAGE).is_some());
    }

    #[derive(PartialEq)]
    enum Revoke {
        Never,
        Starting,
        InTransit,
    }

    fn exercise(when: Revoke) -> Vec<OnMessage> {
        let mut host = Some(grant());
        let execution = host.as_mut().unwrap().queue(HERE, MESSAGE).unwrap();
        assert!(
            host.as_mut()
                .unwrap()
                .queue(HERE, OnMessage([99; 16]))
                .is_none()
        );
        let (started, held) = sync_channel(0);
        let (release, resume) = sync_channel(0);
        let (send, receive) = sync_channel::<Option<Delivery>>(0);
        let (go, proceed) = sync_channel(0);
        let worker = std::thread::spawn(move || {
            let mut receipts = Vec::new();
            started.send(None).unwrap();
            resume.recv().unwrap();
            started.send(Some(execution.clone())).unwrap();
            let delivery = receive.recv().unwrap();
            proceed.recv().unwrap();
            if let Some(delivery) = delivery {
                delivery.dispatch(&execution, |event| receipts.push(event));
            }
            receipts
        });
        assert!(held.recv().unwrap().is_none());
        if when == Revoke::Starting {
            drop(host.take());
            // The replacement has identical IDs and its own pending message.
            let mut replacement = grant();
            replacement.queue(HERE, OnMessage([99; 16])).unwrap();
            host = Some(replacement);
        }
        release.send(()).unwrap();
        let ready = held.recv().unwrap().unwrap();
        let host_ref = host.as_mut().unwrap();
        let delivery = host_ref.ready(&ready);
        assert_eq!(delivery.is_some(), when != Revoke::Starting);
        assert!(host_ref.ready(&ready).is_none());
        send.send(delivery).unwrap();
        if when == Revoke::InTransit {
            drop(host.take());
        }
        go.send(()).unwrap();
        let receipts = worker.join().unwrap();
        drop(host);
        receipts
    }

    #[test]
    fn one_matching_message() {
        assert_eq!(exercise(Revoke::Never), [MESSAGE]);
    }

    #[test]
    fn revoke_during_startup_then_regrant() {
        assert!(exercise(Revoke::Starting).is_empty());
    }

    #[test]
    fn revoke_after_ready_before_dispatch() {
        assert!(exercise(Revoke::InTransit).is_empty());
    }

    #[test]
    fn stopped_generation_cannot_take_replacement_message() {
        let mut host = grant();
        let old = host.queue(HERE, MESSAGE).unwrap();
        let stale = host.ready(&old).unwrap();
        host.stop();
        let new = host.queue(HERE, MESSAGE).unwrap();
        assert!(host.ready(&old).is_none());
        stale.dispatch(&old, |_| panic!("stopped"));
        host.ready(&new)
            .unwrap()
            .dispatch(&old, |_| panic!("wrong execution"));
    }
}
