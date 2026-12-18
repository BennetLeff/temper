# Rejected same-frame diagnostic · U340

The unchanged host suite reached 45/46 with [same-frame Start](../liftguard/frame.patch) on U326. The transport test expects a clean Start at tick 340, when this schedule provides no Hall observation. Its assertion at test_ui_transport.c line 312 failed. No target image was accepted for this trial.

The [negative control](check.sh) requires that single failure, the exact assertion and the normal host failure exit. A clean run, a second failure or a missing test invalidates this record. The [driver](verify.sh) ends at host CTest. It leaves owner sources and test expectations alone. The [demand experiment](../freshstart/README.md) tests a different cadence separately.
