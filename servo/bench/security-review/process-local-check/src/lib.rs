/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

use std::any::Any;
use std::fmt;
use std::sync::{Arc, LazyLock};

use parking_lot::Mutex;
use rustc_hash::FxHashMap;
use serde::{Deserialize, Deserializer, Serialize, Serializer};
use uuid::Uuid;

type Value = Arc<dyn Any + Send + Sync>;

/// A value of a type that only `script` knows, and that can only be used in the process that made
/// it. If a message with the value goes through the constellation in another process, and comes back
/// to this process, then it still has the value.
#[derive(Clone)]
pub struct ProcessLocal(State);

#[derive(Clone)]
enum State {
    Here(Value),
    Away(Token),
}

/// Stands for a value in a message that left the process.
#[derive(Clone, Copy, Deserialize, Serialize)]
struct Token {
    process: Uuid,
    index: u64,
    /// How many copies of the message there are.
    copies: usize,
}

struct SentValue {
    value: Value,
    /// How many copies of the message came back.
    returned: usize,
}

/// The values in messages that left this process and did not come back yet. A value stays here if
/// its message is lost, or goes to another process.
#[derive(Default)]
struct SentValues {
    next_index: u64,
    values: FxHashMap<u64, SentValue>,
}

impl SentValues {
    fn take_copy(&mut self, token: &Token) -> Option<Value> {
        let sent = self.values.get_mut(&token.index)?;
        sent.returned += 1;
        let value = sent.value.clone();
        if sent.returned >= token.copies {
            self.values.remove(&token.index);
        }
        Some(value)
    }
}

static PROCESS: LazyLock<Uuid> = LazyLock::new(Uuid::new_v4);
static SENT_VALUES: LazyLock<Mutex<SentValues>> = LazyLock::new(Default::default);

impl ProcessLocal {
    pub fn new<T: Any + Send + Sync>(value: T) -> Self {
        Self(State::Here(Arc::new(value)))
    }

    /// The value, or `None` if it was made in another process.
    pub fn get<T: Any>(&self) -> Option<&T> {
        match &self.0 {
            State::Here(value) => value.downcast_ref(),
            State::Away(_) => None,
        }
    }

    /// Note that the message with the value is about to be sent on to several receivers, each of
    /// which can be in the process that made the value.
    pub(crate) fn set_copies(&mut self, copies: usize) {
        if let State::Away(token) = &mut self.0 {
            token.copies = copies;
        }
    }
}

impl fmt::Debug for ProcessLocal {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter
            .debug_struct("ProcessLocal")
            .finish_non_exhaustive()
    }
}

impl Serialize for ProcessLocal {
    fn serialize<S: Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        let token = match &self.0 {
            State::Here(value) => {
                let mut sent = SENT_VALUES.lock();
                let index = sent.next_index;
                sent.next_index += 1;
                sent.values.insert(
                    index,
                    SentValue {
                        value: value.clone(),
                        returned: 0,
                    },
                );
                Token {
                    process: *PROCESS,
                    index,
                    copies: 1,
                }
            },
            State::Away(token) => *token,
        };
        token.serialize(serializer)
    }
}

impl<'de> Deserialize<'de> for ProcessLocal {
    fn deserialize<D: Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        let token = Token::deserialize(deserializer)?;
        let value = (token.process == *PROCESS)
            .then(|| SENT_VALUES.lock().take_copy(&token))
            .flatten();
        Ok(Self(value.map_or(State::Away(token), State::Here)))
    }
}

#[cfg(test)]
mod test {
    use super::*;

    #[test]
    fn test_return_to_process() {
        let value = ProcessLocal::new(7_u32);
        let bytes = postcard::to_stdvec(&value).unwrap();
        let returned: ProcessLocal = postcard::from_bytes(&bytes).unwrap();
        assert_eq!(returned.get::<u32>(), Some(&7));
        assert_eq!(returned.get::<u64>(), None);
        // The message can only come back once.
        let returned: ProcessLocal = postcard::from_bytes(&bytes).unwrap();
        assert_eq!(returned.get::<u32>(), None);
    }

    #[test]
    fn test_return_several_copies() {
        let bytes = postcard::to_stdvec(&ProcessLocal::new(7_u32)).unwrap();
        let mut token: Token = postcard::from_bytes(&bytes).unwrap();
        // This is what the constellation does in its own process.
        token.copies = 2;
        let bytes = postcard::to_stdvec(&token).unwrap();
        for expected in [Some(&7), Some(&7), None] {
            let returned: ProcessLocal = postcard::from_bytes(&bytes).unwrap();
            assert_eq!(returned.get::<u32>(), expected);
        }
    }

    #[test]
    fn test_other_process() {
        let token = Token {
            process: Uuid::new_v4(),
            index: 0,
            copies: 1,
        };
        let bytes = postcard::to_stdvec(&token).unwrap();
        let value: ProcessLocal = postcard::from_bytes(&bytes).unwrap();
        assert_eq!(value.get::<u32>(), None);
        // The other process gets its own token back.
        assert_eq!(postcard::to_stdvec(&value).unwrap(), bytes);
    }
}

#[cfg(test)]
mod review_tests {
    use super::*;
    #[test]
    fn dropped_outbound_payload_is_retained() {
        let before = SENT_VALUES.lock().values.len();
        let payload = Arc::new(vec![0u8; 1024]);
        let weak = Arc::downgrade(&payload);
        let message = ProcessLocal::new(payload);
        let bytes = postcard::to_stdvec(&message).unwrap();
        drop(message);
        drop(bytes);
        assert!(weak.upgrade().is_some());
        assert_eq!(SENT_VALUES.lock().values.len(), before + 1);
        println!("Dropped outbound payload still alive; retained entries increased by 1");
    }
    #[test]
    fn partial_broadcast_return_is_retained() {
        let before = SENT_VALUES.lock().values.len();
        let payload = Arc::new(vec![0u8; 1024]);
        let weak = Arc::downgrade(&payload);
        let message = ProcessLocal::new(payload);
        let bytes = postcard::to_stdvec(&message).unwrap();
        drop(message);
        let mut token: Token = postcard::from_bytes(&bytes).unwrap();
        token.copies = 2;
        let bytes = postcard::to_stdvec(&token).unwrap();
        let returned: ProcessLocal = postcard::from_bytes(&bytes).unwrap();
        drop(returned);
        drop(bytes);
        assert!(weak.upgrade().is_some());
        assert_eq!(SENT_VALUES.lock().values.len(), before + 1);
        println!("One of two broadcast copies returned; payload remains retained");
    }
}
