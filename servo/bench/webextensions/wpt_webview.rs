/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

#[path = "../common/mod.rs"]
mod common;

use common::{ServoTest, WebViewDelegateImpl, evaluate_javascript};
use servo::{FixtureState, JSValue, LoopbackGrant, WebView, WebViewBuilder};
use std::rc::Rc;
use std::time::{Duration, Instant};
use url::Url;

struct Installed<'a>(&'a WebView);
impl Drop for Installed<'_> {
    fn drop(&mut self) {
        self.0.remove_loopback_fixture();
    }
}

#[test]
fn manifest_visibility() {
    rustls::crypto::aws_lc_rs::default_provider()
        .install_default()
        .unwrap();
    let test = ServoTest::new();
    let observer = Rc::new(WebViewDelegateImpl::default());
    let view = WebViewBuilder::new(test.servo(), test.rendering_context.clone())
        .delegate(observer.clone())
        .url(Url::parse("data:text/html,<body>ready").unwrap())
        .build();
    assert_eq!(
        evaluate_javascript(&test, view.clone(), "document.body.textContent"),
        Ok(JSValue::String("ready".into()))
    );

    let load = |label: &str, port: u16, expected: Option<i32>| {
        let url = Url::parse(&format!("http://127.0.0.1:{port}/fixture/match.html")).unwrap();
        let reads = script::dom_free_fixture::manifest_reads();
        let before = script::dom_free_fixture::attempts();
        observer.load_status_changed.set(false);
        view.load(url.clone());
        test.spin(|| !observer.load_status_changed.get());
        assert_eq!(view.url(), Some(url));
        let deadline = Instant::now() + Duration::from_secs(15);
        loop {
            let result = evaluate_javascript(&test, view.clone(), "globalThis.wptResult").unwrap();
            if result != JSValue::Undefined {
                assert_eq!(result, JSValue::String("PASS 2".into()), "{label}");
                break;
            }
            assert!(
                Instant::now() < deadline,
                "No testharness completion for {label}"
            );
            test.servo().spin_event_loop();
        }
        // These are sentinels specific to the external fixture, not WPT API assertions.
        assert_eq!(
            evaluate_javascript(
                &test,
                view.clone(),
                "[typeof realmMarker,typeof Object.prototype.fixtureExpando,typeof onProbe].join(',')"
            ),
            Ok(JSValue::String("undefined,undefined,undefined".into()))
        );
        assert_eq!(view.take_loopback_result_for_test(), expected, "{label}");
        let ran = usize::from(expected.is_some());
        assert_eq!(
            script::dom_free_fixture::attempts(),
            (before.0 + ran, before.1 + ran)
        );
        assert_eq!(script::dom_free_fixture::manifest_reads(), reads + 2 * ran);
        println!(
            "fixture {label} harness=PASS tests=2 starts={ran} reads={}",
            2 * ran
        );
    };

    load("uninstalled", 43197, None);
    let folder = std::path::Path::new("components/script/dom_free_fixture");
    let manifest = std::fs::read(folder.join("manifest.json")).unwrap();
    let script = std::fs::read(folder.join("start.js")).unwrap();
    view.register_loopback_fixture(&manifest, &script).unwrap();
    let registration = Installed(&view);
    assert!(!view.arm_loopback_navigation_for_test());
    load("ungranted", 43197, None);
    let grant = LoopbackGrant::from_origin("http://127.0.0.1:43197").unwrap();
    assert!(LoopbackGrant::from_origin("http://127.0.0.1:43198").is_none());
    view.grant_loopback_fixture(grant).unwrap();
    assert!(view.arm_loopback_navigation_for_test());
    load("granted", 43197, Some(1));
    assert!(view.arm_loopback_navigation_for_test());
    load("wrong-origin", 43198, None);
    assert!(view.arm_loopback_navigation_for_test());
    view.disable_loopback_fixture();
    load("disabled", 43197, None);
    drop(registration);
    assert_eq!(view.loopback_fixture_state(), FixtureState::Absent);
    load("removed", 43197, None);
}
