// rustc --edition=2021 -Dwarnings -O post_reset.rs -o /tmp/post_reset
// J4-F versus E. A digital word is a settled input event, never a time step.
// An RC crossing is a separate event holding all level inputs unchanged.
// Only explicit witnesses change fault type during a trace.
use std::collections::{BTreeMap, BTreeSet, VecDeque};

fn check_parts() {
    let mut parts = BTreeMap::new();
    for row in include_str!("parts.tsv").lines() {
        let f: Vec<_> = row.split_whitespace().collect();
        let pins = f[5..].join(" ");
        assert_eq!(f[4].split(',').count(), f.len() - 5);
        assert!(parts.insert(f[0], format!("{} {pins}", f[1])).is_none());
    }
    for (name, expected) in [
        ("U51", "SN74LVC1G27DBVR bias_bad_raw selv_gnd bias_bad j4_clean v3v3 bus_fault"),
        ("U52", "SN74LVC1G132DBVR j4_clean j4_rc selv_gnd j4_clk v3v3"),
        ("U53", "SN74LVC1G123DCTR j4_clk v3v3 j4_clean selv_gnd j4_alive j4_cx j4_rx v3v3"),
        ("U54", "SN74LVC1G74DCTR j4_cmd v3v3 j4_nq_nc selv_gnd j4_latched j4_ready v3v3 v3v3"),
        ("U55", "SN74LVC1G08DBVR j4_latched j4_cmd selv_gnd j4_arm v3v3"),
        ("U56", "SN74LVC1G08DBVR permit_safe v3v3 selv_gnd j4_drive v3v3"),
        ("U57", "TLV809EA29DBZR selv_gnd j4_por v3v3"),
        ("U58", "SN74LVC1G11DBVR j4_alive selv_gnd j4_por j4_clrn v3v3 j4_ok"),
        ("U59", "SN74LVC1G17DBVR j4_buf_nc permit selv_gnd j4_cmd v3v3"),
        ("U60", "SN74LVC1G74DCTR j4_clk v3v3 j4_first_nc selv_gnd j4_first j4_clrn v3v3 v3v3"),
        ("U61", "SN74LVC1G74DCTR j4_clk j4_first j4_ready_nc selv_gnd j4_ready j4_clrn v3v3 v3v3"),
        ("U62", "SN74LVC1G132DBVR j4_clk v3v3 selv_gnd j4_inverted v3v3"),
        ("U63", "SN74LVC1G74DCTR j4_inverted v3v3 j4_post1_nc selv_gnd j4_post1 j4_post_en v3v3 v3v3"),
        ("U64", "SN74LVC1G74DCTR j4_inverted j4_post1 j4_post2_nc selv_gnd j4_post2 j4_post_en v3v3 v3v3"),
        ("U65", "SN74LVC1G11DBVR j4_arm selv_gnd j4_post2 permit_safe v3v3 j4_cmd2"),
        ("U66", "SN74LVC1G86DBVR permit_safe j4_drive selv_gnd j4_diff v3v3"),
        ("U67", "SN74LVC1G132DBVR j4_delay v3v3 selv_gnd j4_ok v3v3"),
        ("U68", "SN74LVC1G17DBVR j4_buf2_nc permit selv_gnd j4_cmd2 v3v3"),
        ("U69", "SN74LVC1G11DBVR j4_arm selv_gnd j4_cmd2 j4_post_en v3v3 j4_latched"),
        ("R156", "0603WAF1002T5E j4_diff j4_delay"),
        ("C178", "C0603C102J5GACTU j4_delay selv_gnd"),
    ] {
        assert_eq!(parts[name], expected, "{name}");
    }
}

// Nodes 51..69 are IC outputs except U52 clock, which is external to
// this model. Node 9 is the shared conductor, node 0 means no fault.
type Fault = (u8, bool);
const OK: Fault = (0, false);
#[derive(Default, Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
struct State {
    clean: bool, alive: bool, cmd: bool, first: bool, ready: bool, latched: bool,
    inverted: bool, enable: bool, q63: bool, q64: bool,
    grant: bool, report: bool, mismatch: bool, threshold: bool,
}
impl State {
    fn pending(self) -> bool { self.mismatch != self.threshold }
    fn step(self, f: bool, fault: Fault, prev_clk: bool, word: u8, crossing: bool) -> Self {
        let pin = |node: u8, value| if fault.0 == node {fault.1} else {value};
        let request = pin(9,word & 1 != 0);
        let cmd = pin(59,request);
        let veto = pin(68,request);
        let clean = pin(51,word & 14 == 0);
        let por = pin(57,word & 16 != 0);
        let clk = word & 32 != 0;
        let trigger = !clk && (!self.clean || prev_clk);
        let alive = pin(53,clean && (trigger || self.alive && word & 64 == 0));
        let threshold = if crossing { assert!(self.pending()); self.mismatch } else { self.threshold };
        let clear_n = pin(58,alive && por && pin(67,!threshold));
        let rise = !prev_clk && clk;
        let first = pin(60,clear_n && (self.first || rise));
        let ready = pin(61,clear_n && if rise {self.first} else {self.ready});
        let latched = pin(54,ready && (self.latched || self.ready && cmd && !self.cmd));
        let arm = pin(55,latched && cmd);
        // The only difference from E is the U69 gate on both asynchronous clears.
        let enable = if f {pin(69,arm && veto && latched)} else {arm};
        let inverted = pin(62,!clk);
        // Asserted clear dominates. A simultaneous release misses this edge.
        let sample = self.enable && inverted && !self.inverted;
        let q63 = pin(63,enable && (sample || self.q63));
        let q64 = pin(64,enable && if sample {self.q63} else {self.q64});
        let grant = pin(65,arm && q64 && veto);
        let report = pin(56,grant);
        let mismatch = pin(66,grant != report);
        Self { clean,alive,cmd,first,ready,latched,inverted,enable,q63,q64,grant,report,mismatch,threshold }
    }
}

#[derive(Clone,Copy,Debug,PartialEq,Eq,PartialOrd,Ord)]
struct Pair {
    e: State, f: State,
    levels: u8, // external levels, collapsing three monitor inputs into one
    falls: u8,  // saturating count in the external high interval
}
impl Pair {
    fn initial() -> Self {
        let reset=State{inverted:true,..State::default()};
        Self{e:reset,f:reset,levels:2,falls:0}
    }
    fn word(self,w:u8,fault:Fault) -> Self {
        let clk=self.levels & 32 != 0;
        let falls=if w&1==0 || self.levels&1==0 {0} else {
            (self.falls+u8::from(clk && w&32==0)).min(2)
        };
        let levels=(w&49) | (u8::from(w&14!=0)<<1);
        Self {e:self.e.step(false,fault,clk,w,false), f:self.f.step(true,fault,clk,w,false),levels,falls}
    }
    fn pending(self) -> bool {
        // Single faults that affect the comparator or U56 leave both
        // variants otherwise healthy and on the same threshold schedule.
        assert_eq!(self.e.pending(),self.f.pending());
        self.f.pending()
    }
    fn cross(self,fault:Fault) -> Self {
        assert!(self.pending());
        let clk=self.levels&32!=0;
        Self {e:self.e.step(false,fault,clk,self.levels,true),
              f:self.f.step(true,fault,clk,self.levels,true),..self}
    }
    fn settle(mut self,fault:Fault) -> Self {
        for _ in 0..2 {
            if !self.pending() {break}
            self=self.cross(fault);
        }
        assert!(!self.pending());
        self
    }
}

// Nominal history uses only physical input events, never the circuit state.
#[derive(Clone,Copy,Default,PartialEq,Eq,PartialOrd,Ord)]
struct History { healthy:bool, alive:bool, request:bool, clk:bool, rises:u8, qualified:Option<u8> }
impl History {
    fn next(self,w:u8)->Self {
        let healthy=w&14==0;
        let clk=w&32!=0;
        let request=w&1!=0;
        let alive=healthy && ((!clk && (self.clk || !self.healthy)) || (self.alive && w&64==0));
        let valid=alive && w&16!=0;
        let rises=if valid {(self.rises+u8::from(!self.clk && clk)).min(2)} else {0};
        let qualified=if !valid || !request {None}
            else if !self.request && self.rises==2 {Some(0)}
            else {self.qualified.map(|n|(n+u8::from(!clk && self.clk)).min(2))};
        Self {healthy,alive,request,clk,rises,qualified}
    }
}

fn nominal()->BTreeSet<Pair> {
    let start=(Pair::initial(),History::default());
    let mut queue=VecDeque::from([start]);
    let mut seen=BTreeSet::from([start]);
    while let Some((s,h))=queue.pop_front() {
        for w in 0..128 {
            let t=s.word(w,OK);
            let k=h.next(w);
            assert_eq!(t.e,t.f);
            let v=t.f;
            assert_eq!((v.first,v.ready,v.enable,v.q63,v.q64,v.grant,v.report),
                (k.rises>0,k.rises==2,k.qualified.is_some(),k.qualified.unwrap_or(0)>0,
                 k.qualified==Some(2),k.qualified==Some(2),k.qualified==Some(2)));
            assert!(!t.pending());
            if seen.insert((t,k)) {queue.push_back((t,k));}
        }
    }
    let states:BTreeSet<_>=seen.iter().map(|x|x.0).collect();
    println!("Nominal history matched both variants in {} augmented states, {} digital transitions.",seen.len(),seen.len()*128);
    states
}

fn explore(nominal:&BTreeSet<Pair>) {
    let mut early=[BTreeSet::new(),BTreeSet::new()];
    let mut low=[BTreeSet::new(),BTreeSet::new()];
    let mut hidden=[BTreeSet::new(),BTreeSet::new()];
    let (mut transitions,mut crossings,mut variants)=(0u64,0,0);
    for node in [9,51,53,54,55,56,57,58,59,60,61,62,63,64,65,66,67,68,69] {
        for stuck in [false,true] {
            let fault=(node,stuck);
            variants+=1;
            // Start from every nominal state. A fault can arise on the next digital event.
            let mut queue:VecDeque<_>=nominal.iter().copied().collect();
            let mut seen=nominal.clone();
            while let Some(s)=queue.pop_front() {
                let inputs=(0..128).map(|w|s.word(w,fault));
                let threshold=s.pending().then(||s.cross(fault));
                crossings+=usize::from(threshold.is_some());
                transitions+=128;
                for t in inputs.chain(threshold) {
                    let stable=t.settle(fault);
                    if node!=69 {assert!(!t.f.grant || t.e.grant, "{fault:?} {t:?}");}
                    for (i,(v,h)) in [(t.e,stable.e),(t.f,stable.f)].iter().enumerate() {
                        if v.grant {
                            if t.levels&1==0 {low[i].insert(fault);}
                            else if t.falls<2 {early[i].insert(fault);}
                            if !v.report {hidden[i].insert(fault);}
                        }
                        assert!(!h.grant || h.report);
                    }
                    if seen.insert(t) {queue.push_back(t);}
                }
            }
        }
    }
    println!("{variants} paired single-fault graphs, {transitions} digital transitions, {crossings} optional RC crossings.");
    println!("Grant during external LOW, E and F {low:?}");
    println!("Grant with fewer than two falls in the external HIGH interval, E and F {early:?}");
    println!("Hidden grant before RC settling, E and F {hidden:?}. None after holding inputs and scheduling all pending crossings.");
    assert_eq!(low,[BTreeSet::from([(9,true),(65,true)]),BTreeSet::from([(9,true),(65,true)])]);
    assert_eq!(hidden,[BTreeSet::from([(56,false)]),BTreeSet::from([(56,false)])]);
}

fn main() {
    check_parts();
    println!("J4-F versus E, settled events. 9 means shared J4.9, other numbers are U references. true means stuck high.");
    let states=nominal();
    explore(&states);
}
