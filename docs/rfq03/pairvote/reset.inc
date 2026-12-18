* A separate rising request is accepted only during disarm and after both
* timer indications have returned low. An already high request cannot count.
aResetInput [reset_request] [reset_edge] sense
aBusy [p late] busy gate
aAcceptReset one reset_edge NULL busy reset_grant NULL mem
aLock one late NULL reset_grant expired NULL mem
