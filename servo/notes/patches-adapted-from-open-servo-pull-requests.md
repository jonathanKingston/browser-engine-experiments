# Patches adapted from open Servo pull requests

These stages adapt upstream pull requests which had not merged at the current pin. Each focused pair ran on Linux x86_64, with URLs and 60 controls chosen before measuring. Every page whose result changed ran twice more on both builds. Drop a stage once its upstream change reaches the pin.

[`smallcaps`](../results/focused/smallcaps.json.gz) covers 428 URLs. Nine pages gained a pass, seven of them passed by both Chrome and Safari, with no page or assertion losses. All nine repeated.
