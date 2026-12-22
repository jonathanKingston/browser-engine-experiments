**Accept an infinite end time for text track cues.** The `VTTCue` constructor and `endTime` take positive infinity, and throw a `TypeError` for negative infinity and NaN.
