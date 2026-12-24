**Don't cache a preflight with a negative max age.** Servo treated the value as missing and used the default of five seconds. Other browsers don't cache these.
