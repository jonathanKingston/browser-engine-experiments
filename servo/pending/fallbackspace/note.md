**Leave the white space after a `var()` fallback out of the value.** `var(--a, b )` kept the last space in a custom property. Drop when upstream Stylo trims it.
