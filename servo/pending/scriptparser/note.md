**Let the network code ask whether a text is a script.** SpiderMonkey parses it on a thread of its own, or with `--multiprocess` in a process of its own. Nothing uses it before `opaqueparser`.
