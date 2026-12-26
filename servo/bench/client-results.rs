// client-results.py appends the queue and client methods from the replayed Servo source.
use std::cell::RefCell;
use std::collections::VecDeque;
use std::eprintln as error;
use std::sync::{Arc, MutexGuard, mpsc};

// Match parking_lot's lock signature and fail immediately on a nested lock.
#[derive(Default)]
struct Mutex<T>(std::sync::Mutex<T>);
impl<T> Mutex<T> {
    fn new(value: T) -> Self {
        Self(std::sync::Mutex::new(value))
    }

    fn lock(&self) -> MutexGuard<'_, T> {
        self.0.try_lock().unwrap()
    }
}

type ServiceWorkerAlgorithmResult = u8;
type ServiceWorkerClientId = u8;
type Callback = Arc<dyn Fn(Result<u8, ()>) + Send + Sync>;
struct GenericCallback;
impl GenericCallback {
    fn new(f: impl FnMut(Result<u8, ()>) + Send + 'static) -> Result<Callback, ()> {
        let callback = Mutex::new(f);
        Ok(Arc::new(move |message| callback.lock()(message)))
    }
}

type Task = Box<dyn FnOnce(()) + Send>;
macro_rules! task {
    ($name:ident: $body:expr) => {
        $body
    };
}

// The fake global only supplies a task source and selects the window client path.
#[derive(Clone)]
struct SendableTaskSource(mpsc::Sender<Task>);
impl SendableTaskSource {
    fn queue(&self, task: impl FnOnce(()) + Send + 'static) {
        self.0.send(Box::new(task)).unwrap();
    }

    fn task_manager(&self) -> &Self {
        self
    }
    fn dom_manipulation_task_source(&self) -> &Self {
        self
    }
    fn to_sendable(&self) -> Self {
        self.clone()
    }
    fn pipeline_id(&self) {}
    fn creation_url(&self) {}
    fn service_worker_claim_url(&self) {}
    fn downcast<T>(&self) -> Option<&T> {
        None
    }
    fn is<T>(&self) -> bool {
        false
    }
}

struct ServiceWorkerGlobalScope;
impl ServiceWorkerGlobalScope {
    fn service_worker_id(&self) {}
}
struct SharedWorkerGlobalScope;
#[derive(Clone)]
enum ServiceWorkerClientOwner {
    Pipeline(()),
    ServiceWorker(()),
    SharedWorker,
}

#[derive(Clone)]
struct ServiceWorkerClient {
    id: ServiceWorkerClientId,
    owner: ServiceWorkerClientOwner,
    url: (),
    claim_url: (),
    callback: Callback,
}

#[derive(Clone)]
struct Trusted<T>(T);
impl<T: Clone> Trusted<T> {
    fn new(value: &T) -> Self {
        Self(value.clone())
    }
    fn root(&self) -> &T {
        &self.0
    }
}

#[derive(Clone)]
struct ServiceWorkerContainer {
    client_results: RefCell<Option<Arc<Mutex<ClientResults>>>>,
    client: RefCell<Option<ServiceWorkerClient>>,
    source: RefCell<SendableTaskSource>,
    delivered: Arc<Mutex<Vec<u8>>>,
}

impl ServiceWorkerContainer {
    fn global(&self) -> SendableTaskSource {
        self.source.borrow().clone()
    }

    fn handle_algorithm_result(&self, _: (), value: u8) {
        self.delivered.lock().push(value);
    }

    fn start(&self, id: ServiceWorkerClientId) -> Callback {
        self.set_up_client(id);
        self.client.borrow().as_ref().unwrap().callback.clone()
    }
}

fn document() -> (ServiceWorkerContainer, mpsc::Receiver<Task>) {
    let (sender, receiver) = mpsc::channel();
    let container = ServiceWorkerContainer {
        client_results: RefCell::default(),
        client: RefCell::default(),
        source: RefCell::new(SendableTaskSource(sender)),
        delivered: Arc::default(),
    };
    (container, receiver)
}

fn run_tasks(tasks: &mpsc::Receiver<Task>, count: usize) {
    for _ in 0..count {
        let task = tasks.try_recv().unwrap();
        task(());
    }
    assert!(tasks.try_recv().is_err());
}

#[test]
fn late_results_stay_discarded() {
    let (container, tasks) = document();
    let callback = container.start(1);
    let results = Arc::downgrade(container.client_results.borrow().as_ref().unwrap());
    callback(Ok(1));
    drop(tasks.try_recv().unwrap()); // The document's tasks are cancelled on teardown.
    assert_eq!(results.upgrade().unwrap().lock().pending.len(), 1);
    container.discard_client_results();
    assert!(container.client_results.borrow().is_none());
    let deliveries = Arc::downgrade(&container.delivered);
    drop(container);
    assert!(deliveries.upgrade().is_none());
    {
        let results = results.upgrade().unwrap();
        assert!(results.lock().container.is_none());
        assert!(results.lock().pending.is_empty());
    }
    // Only the manager's callback holds the queue. Deliver after teardown without timers.
    std::thread::scope(|scope| {
        scope.spawn(|| {
            callback(Ok(2));
            callback(Ok(3));
        });
    });
    assert!(tasks.try_recv().is_err());
    assert_eq!(results.upgrade().unwrap().lock().pending.len(), 0);
}

#[test]
fn live_results_run_once_in_order() {
    let (container, tasks) = document();
    let callback = container.start(1);
    callback(Ok(1));
    callback(Ok(2));
    assert!(container.delivered.lock().is_empty());
    let first = tasks.try_recv().unwrap();
    first(());
    assert_eq!(*container.delivered.lock(), [1]);
    callback(Ok(3));
    run_tasks(&tasks, 2);
    assert_eq!(*container.delivered.lock(), [1, 2, 3]);
}

#[test]
fn reused_blank_client_requeues_pending_results_on_the_new_source() {
    let (container, old_tasks) = document();
    let callback = container.start(1);
    callback(Ok(1));
    callback(Ok(2));
    assert_eq!(old_tasks.try_iter().count(), 2); // Cancel the old document's tasks.
    let (sender, tasks) = mpsc::channel();
    container.source.replace(SendableTaskSource(sender));
    assert!(Arc::ptr_eq(&callback, &container.start(1)));
    callback(Ok(3));
    assert!(old_tasks.try_recv().is_err());
    run_tasks(&tasks, 3);
    assert_eq!(*container.delivered.lock(), [1, 2, 3]);
}

#[test]
fn new_client_is_independent_of_the_discarded_callback() {
    let (container, tasks) = document();
    let old = container.start(1);
    container.discard_client_results();
    let new = container.start(2);
    new(Ok(1));
    old(Ok(2));
    new(Ok(3));
    run_tasks(&tasks, 2);
    assert_eq!(*container.delivered.lock(), [1, 3]);
}
