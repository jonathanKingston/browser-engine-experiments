/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

        // The source may not know yet that the target switched to another browsing context group. A
        // script that closed its own `WebView` can still send messages, and has no group anymore.
        if self.webviews.contains_key(&source_webview) &&
            !self.are_in_same_browsing_context_group(source_webview, target_webview)
        {
            return;
        }

