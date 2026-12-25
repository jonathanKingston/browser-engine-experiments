**Check the object of a compound assignment before the key.** `null[key] += 1` converted the key to a property key before it threw.
