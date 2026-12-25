**Round computed track sizes to four decimals.** `getComputedStyle()` showed the rounding errors of `f32` in positions, such as `33.333313px`. Drop when upstream Taffy keeps the sizes without errors.
