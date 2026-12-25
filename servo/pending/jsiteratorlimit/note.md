**Check the limits of take() and drop().** `Iterator.prototype.take()` and `drop()` throw a `RangeError` for finite limits above 2<sup>53</sup> - 1, and close the iterator. Taken from Firefox.
