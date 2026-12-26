/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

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

