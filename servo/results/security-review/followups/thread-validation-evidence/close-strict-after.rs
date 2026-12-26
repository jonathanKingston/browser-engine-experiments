/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

// Component support types and independent routing/lifetime expectations.
// group_guard.py inserts the unchanged Servo group guard and lookup methods.
// This is not a Constellation, IPC, navigation, or browser implementation.
use std::cell::RefCell;
use std::collections::HashMap;
use std::rc::{Rc, Weak};

type WebViewId = u32;
type PipelineId = u32;

#[derive(Default)]
struct BrowsingContextGroup;

struct ConstellationWebView {
    group: Rc<RefCell<BrowsingContextGroup>>,
}

impl ConstellationWebView {
    fn browsing_context_group(&self) -> Rc<RefCell<BrowsingContextGroup>> {
        self.group.clone()
    }
}

struct Pipeline {
    webview_id: WebViewId,
    browsing_context_group: Weak<RefCell<BrowsingContextGroup>>,
}

#[derive(Default)]
struct Constellation {
    webviews: HashMap<WebViewId, ConstellationWebView>,
    pipelines: HashMap<PipelineId, Pipeline>,
}

impl Constellation {
    fn browsing_context_group_for_webview_id(
        &self,
        webview_id: &WebViewId,
    ) -> Option<Rc<RefCell<BrowsingContextGroup>>> {
        self.webviews
            .get(webview_id)
            .map(ConstellationWebView::browsing_context_group)
    }

    fn are_in_same_browsing_context_group(&self, first: WebViewId, second: WebViewId) -> bool {
        first == second ||
            self.browsing_context_group_for_webview_id(&first)
                .zip(self.browsing_context_group_for_webview_id(&second))
                .is_some_and(|(first, second)| Rc::ptr_eq(&first, &second))
    }

    fn group_guard(
        &self,
        source_webview: WebViewId,
        target_webview: WebViewId,
        source_pipeline: PipelineId,
        delivered: &mut bool,
    ) {
        // Use the source document's group, not the current group of its WebView. An older
        // document can finish its script after a group switch or WebView destruction. Missing
        // source pipelines or groups must not authorize delivery to the target's current group.
        let same_group = self
            .pipelines
            .get(&source_pipeline)
            .filter(|source| source.webview_id == source_webview)
            .and_then(|source| source.browsing_context_group.upgrade())
            .zip(self.browsing_context_group_for_webview_id(&target_webview))
            .is_some_and(|(source, target)| Rc::ptr_eq(&source, &target));
        if !same_group {
            return;
        }


        *delivered = true;
    }

    fn allows(&self, source: WebViewId, target: WebViewId, pipeline: PipelineId) -> bool {
        let mut delivered = false;
        self.group_guard(source, target, pipeline, &mut delivered);
        delivered
    }
}

const AFTER: bool = true;
const BEFORE_BYPASS: bool = false;

struct Scene {
    engine: Constellation,
    original_group: Rc<RefCell<BrowsingContextGroup>>,
    other_group: Rc<RefCell<BrowsingContextGroup>>,
}

impl Scene {
    fn new() -> Self {
        let original_group = Rc::new(RefCell::new(BrowsingContextGroup));
        let other_group = Rc::new(RefCell::new(BrowsingContextGroup));
        let mut engine = Constellation::default();
        engine.webviews.insert(1, ConstellationWebView { group: original_group.clone() });
        engine.webviews.insert(2, ConstellationWebView { group: original_group.clone() });
        engine.webviews.insert(3, ConstellationWebView { group: other_group.clone() });
        engine.pipelines.insert(10, Pipeline {
            webview_id: 1,
            browsing_context_group: Rc::downgrade(&original_group),
        });
        Self { engine, original_group, other_group }
    }

    fn close_source(&mut self) {
        self.engine.webviews.remove(&1);
    }

    fn switch_then_close_source(&mut self) {
        // Simulate a retiring document retaining its original identity while a
        // replacement document's WebView gets a new group, then closes. Actual
        // engine initialization/switch ordering is outside this component test.
        self.engine.webviews.get_mut(&1).unwrap().group = self.other_group.clone();
        self.close_source();
    }
}

fn check(name: &str, actual: bool, strict_before: bool, bypass_before: bool, after: bool) {
    let expected = if AFTER { after } else if BEFORE_BYPASS { bypass_before } else { strict_before };
    println!("{{\"case\":\"{name}\",\"allowed\":{actual},\"expected\":{expected},\"desired_allowed\":{after},\"known_unsafe_acceptance\":{},\"pass\":{}}}", actual && !after, actual == expected);
    assert_eq!(actual, expected, "{name}");
}

fn main() {
    let mut scene = Scene::new();
    check("live_same_group", scene.engine.allows(1, 2, 10), true, true, true);
    check("live_different_group", scene.engine.allows(1, 3, 10), false, false, false);
    check("live_same_webview", scene.engine.allows(1, 1, 10), true, true, true);
    check("live_unknown_pipeline", scene.engine.allows(1, 2, 99), true, true, false);
    scene.engine.pipelines.insert(14, Pipeline {
        webview_id: 9,
        browsing_context_group: Rc::downgrade(&scene.original_group),
    });
    check("live_mismatched_source_pipeline", scene.engine.allows(1, 2, 14), true, true, false);
    scene.engine.pipelines.insert(15, Pipeline {
        webview_id: 1,
        browsing_context_group: Weak::new(),
    });
    check("live_uninitialized_pipeline_group", scene.engine.allows(1, 2, 15), true, true, false);

    let mut live_switched = Scene::new();
    live_switched.engine.webviews.get_mut(&1).unwrap().group = live_switched.other_group.clone();
    live_switched.engine.pipelines.insert(20, Pipeline {
        webview_id: 1,
        browsing_context_group: Rc::downgrade(&live_switched.other_group),
    });
    check("retiring_live_document_cannot_inherit_replacement_group", live_switched.engine.allows(1, 3, 10), true, true, false);
    check("retiring_live_document_keeps_original_group", live_switched.engine.allows(1, 2, 10), false, false, true);
    check("active_replacement_document_uses_its_group", live_switched.engine.allows(1, 3, 20), true, true, true);
    check("retiring_live_document_cannot_message_replacement_webview", live_switched.engine.allows(1, 1, 10), true, true, false);

    scene.close_source();
    check("closing_known_same_group", scene.engine.allows(1, 2, 10), false, true, true);
    check("closing_different_group", scene.engine.allows(1, 3, 10), false, true, false);
    check("closing_unknown_pipeline", scene.engine.allows(1, 2, 99), false, true, false);
    check("closing_mismatched_source_webview", scene.engine.allows(9, 2, 10), false, true, false);
    check("closing_missing_target_group", scene.engine.allows(1, 4, 10), false, true, false);

    let dead_group = Rc::new(RefCell::new(BrowsingContextGroup));
    scene.engine.pipelines.insert(11, Pipeline {
        webview_id: 1,
        browsing_context_group: Rc::downgrade(&dead_group),
    });
    drop(dead_group);
    assert!(scene.engine.pipelines[&11].browsing_context_group.upgrade().is_none());
    check("closing_expired_source_group", scene.engine.allows(1, 2, 11), false, true, false);

    let mut switched = Scene::new();
    switched.switch_then_close_source();
    check("retiring_document_cannot_inherit_replacement_group", switched.engine.allows(1, 3, 10), false, true, false);
    check("retiring_document_keeps_original_group", switched.engine.allows(1, 2, 10), false, true, true);
    switched.engine.pipelines.remove(&10);
    check("exited_pipeline_has_no_authorization", switched.engine.allows(1, 2, 10), false, true, false);

    // Holding a pipeline identity must not retain a group. A guard invocation
    // may upgrade it temporarily but must release that strong reference.
    let mut lifetime = Scene::new();
    lifetime.close_source();
    let strong_before = Rc::strong_count(&lifetime.original_group);
    let weak_before = Rc::weak_count(&lifetime.original_group);
    lifetime.engine.pipelines.insert(12, Pipeline {
        webview_id: 1,
        browsing_context_group: Rc::downgrade(&lifetime.original_group),
    });
    assert_eq!(Rc::strong_count(&lifetime.original_group), strong_before);
    assert_eq!(Rc::weak_count(&lifetime.original_group), weak_before + 1);
    let _ = lifetime.engine.allows(1, 2, 12);
    assert_eq!(Rc::strong_count(&lifetime.original_group), strong_before);
    lifetime.engine.pipelines.remove(&12);
    assert_eq!(Rc::weak_count(&lifetime.original_group), weak_before);
    println!("{{\"case\":\"weak_identity_does_not_retain_group\",\"pass\":true}}");
}
