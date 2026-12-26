/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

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
