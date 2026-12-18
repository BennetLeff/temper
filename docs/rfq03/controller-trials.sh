#!/bin/sh
# Disposable U137 scratch only. Each subsequent check uses its own variant.
set -eu
test -f .scratch && test -f j7/stitches.tsv && test -f cad/fit.tsv || exit 1
here=$(cd "$(dirname "$0")" && pwd)
root=${1:?original Temper root}
cmp j7/stitches.tsv "$here/j7/stitches.tsv"
cmp cad/fit.tsv "$here/offset/chassis/fit.tsv"
sh "$here/assembly/check.sh" "$PWD/stencil"
sh "$here/rtd/run.sh" "$root"
sh "$here/rtd/read.sh" "$root"
(cd rtd; sh "$here/rtd/stencil.sh")
sh "$here/j3fit/run.sh" "$root"
(cd j3fit; sh "$here/j3fit/chassis.sh" "$root"; cmp fit.tsv "$here/j3fit/fit.tsv")
sh "$here/combined/run.sh" "$root"
sh "$here/combined/read.sh" "$root"
sh "$here/registration/check.sh" "$PWD/combined"
sh "$here/backvias/run.sh" "$root"
(cd backvias; sh "$here/rotation/check.sh" "$root")
sh "$here/rear/check.sh" "$PWD/backvias" "$PWD/combined" "$root" "$PWD/stencil"
sh "$here/angular/run.sh" "$root"
(cd angular; sh "$here/anglefit/check.sh" "$root")
sh "$here/angleart/check.sh" "$PWD/angular" "$PWD/combined" "$root" "$PWD/stencil"
sh "$here/register/run.sh" "$root"
(cd register; sh "$here/regfit/check.sh" "$root")
sh "$here/regart/check.sh" "$PWD/register" "$PWD/combined" "$root" "$PWD/stencil"
sh "$here/relief/run.sh" "$root"
(cd rescue; sh "$here/j3limit/check.sh" "$root")
sh "$here/maskfit/run.sh" "$root"
sh "$here/maskfit/art.sh" "$PWD/maskfit" "$PWD/combined"
sh "$here/joined/run.sh" "$root"
(cd joined; sh "$here/joinfit/check.sh" "$root")
sh "$here/joinart/check.sh" "$PWD/joined" "$PWD/combined" "$root" "$PWD/stencil"
sh "$here/rim/run.sh" "$root"
(cd rim; sh "$here/rim/locate.sh")
sh "$here/windows/check.sh" "$root"
sh "$here/rimnext/run.sh" "$root"
sh "$here/union/check.sh" "$root"
sh "$here/rimfront/run.sh" "$root"
sh "$here/windowshift/replay.sh" "$root"
sh "$here/rimreserve/run.sh" "$root"
sh "$here/fillets/replay.sh" "$root"
sh "$here/rimrear/run.sh" "$root"
sh "$here/frontdrill/check.sh" "$root"
sh "$here/rimin2/run.sh" "$root"
sh "$here/viafan/check.sh" "$root"
sh "$here/rimfinish/run.sh" "$root"
sh "$here/masktrial/check.sh" "$root"
echo 'Controller trials reproduced. No placement, panel or assembly release.'
