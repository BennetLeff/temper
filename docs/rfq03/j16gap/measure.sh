#!/bin/sh
# Tap the same polygon differences the U357 reader measures, without changing them.
set -eu
: "${parent:?}" "${kpy:?}"
sed -e 's@    for net in .*@    for net in ["bias_good_j16","BIAS_GOOD_RB"]:@' \
    -e 's/len(rows)==56/len(rows)==8/' "$parent/planes.py" >feedback.py
sed '/measures.extend/i\
        if net == "bias_good_j16" and layer == k.B_Cu and grow == 0:\
            with open("bounds.tsv","w") as out:\
                for i in range(actual.OutlineCount()):\
                    subset=actual.Subset(i,i+1)\
                    box=subset.BBox()\
                    print(box.GetX(),box.GetY(),box.GetWidth(),box.GetHeight(),subset.Area(),sep="\\t",file=out)
' "$parent/adapters/clock.py" >adapters/clock.py
LC_ALL=en_US.UTF-8 "$kpy" -IB feedback.py >feedback.tsv 2>feedback.log || { tail feedback.log;exit 1; }
cat bounds.tsv
