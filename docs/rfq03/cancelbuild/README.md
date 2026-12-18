# Turn cancellation target · U291

The [build](verify.sh) applies only the [cancellation patch](../earlyread/cancel.patch) after the U260 compact queue changes. It retains the fixed 5 ms Hall period and full publication guard. The unsafe early snapshot exists only in a host counterexample. All 46 host tests passed normally and with sanitizers. Two isolated ESP32-S3 INHIBITED builds matched all [four artifact hashes](images.sha256). No firmware was installed.

This trial discards push-and-turn input and motion during the release interval. Review that policy before adoption. Repeated sampling collisions can still starve valid inputs. No timing or electrical qualification follows from compilation. Keep J4 disconnected and manufacturing on hold.

With the [ESP-IDF environment](../UI.md) active, run `sh docs/rfq03/cancelbuild/check.sh /Users/bennet/Desktop/temper` from the integration checkout.
