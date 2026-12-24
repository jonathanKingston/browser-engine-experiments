# The series on Servo 875075355c

`pins.json` is the source manifest from before the third upstream rebase, with all 1,756 stages through `topanchormode`. `index.json` has the digest of that file and of every patch it names, and the experiments commit that holds the original patches. The [d799 snapshot](../d7997db411/README.md) works the same way.

The [move to `158dd1a988`](../../notes/rebase-158dd1a988.md) needed a resolved patch for 115 stages. Nine of them lost a patch that upstream made unnecessary. Most of the other patches only have new line numbers and blob names. Replay reuses a current file when its digest matches, and reads the rest from Git history.

```sh
python3 scripts/replay_servo.py --pin 875075355c13ed501ee9018ed0ba992d526addb6 --out .runs/servo-old
```
