* Check disarm on both illustrative clocks before accepting a new reset edge.
* These short intervals do not fulfill the controller's 1 ms history requirement.
aBusy [p late raw bus bad ~va ~vb] busy gate
aLowA one tick_a NULL busy low_a NULL mem
aLowB one tick_b NULL busy low_b NULL mem
aLow2A low_a tick_a NULL busy quiet_a NULL mem
aLow2B low_b tick_b NULL busy quiet_b NULL mem
aNotYet [busy ~quiet_a ~quiet_b] wait_reset gate
aAcceptReset one reset_edge NULL wait_reset reset_grant NULL mem
