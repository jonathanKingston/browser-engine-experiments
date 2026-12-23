**Report a blocked frame to a parent in another script thread.** The new document looked for its parent in its own thread, so violations for `data:`, sandboxed and cross-site frames were lost.
