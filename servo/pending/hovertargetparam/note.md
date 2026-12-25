**Take the hover target as a plain reference.** `connected_hover_target` took `&DomRoot<Element>`, which Servo’s tidy check rejects where `&Element` does. No change in behavior.
