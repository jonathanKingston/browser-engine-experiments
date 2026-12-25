**Round used lengths from `calc()` like plain percentages.** `calc(33.3% + 0px)` and `33.3%` could differ by a layout unit. Drop when upstream Stylo rounds both the same way.
