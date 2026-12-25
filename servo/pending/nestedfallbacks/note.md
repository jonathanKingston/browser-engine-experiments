**Expose nested `var()` fallbacks in typed OM.** A `var()` inside the fallback of another is now a `CSSVariableReferenceValue`, not text. Drop when upstream splits nested fallbacks.
