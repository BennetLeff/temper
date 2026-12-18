#!/bin/sh
# Verify an owner freeze against trusted local source bytes. Never run code
# from an externally supplied frozen/ directory.
set -eu
export LC_ALL=C
src=$(cd "$1" && pwd)
frozen=$(cd "$2" && pwd)
sha(){ shasum -a256 "$1" | cut -d' ' -f1; }
cd "$src"
sources=$(find elec/src -name '*.ato' -type f -exec shasum -a256 {} + |
    jq -Rn '[inputs | split("  ") | {key:.[1],value:.[0]}] | from_entries')
exporter=$(sha tools/circuit_export.py)
cd "$frozen"
grep -Fqx '    (tool "atopile"))' default.net
jq -e --slurpfile resolved resolved-components.json \
    --argjson sources "$sources" --arg exporter "$exporter" \
    --arg net "$(sha default.net)" --arg csv "$(sha default.csv)" \
    --arg json "$(sha resolved-components.json)" '
    .schema=="temper.controller.source-build.v1" and
    .atopile=="0.2.69" and .entry=="elec/src/controller.ato:SelvController" and
    .build_command=="uv tool run --offline --from atopile==0.2.69 ato --non-interactive build elec/src/controller.ato:SelvController" and
    .returncode==0 and .build_report_failed==false and
    .exporter_sha256==$exporter and ($sources|length)==14 and .source_sha256==$sources and
    .frozen_sha256=={"default.net":$net,"default.csv":$csv,"resolved-components.json":$json} and
    ($resolved|length)==1 and ($resolved[0] |
      .schema=="temper.circuit-export.v1" and .atopile_version=="0.2.69" and
      .entry=="UNIT/elec/src/controller.ato:SelvController" and .source_sha256==$sources and
      .build_sha256["build/default.net"]==$net and .build_sha256["build/default.csv"]==$csv)
' build-receipt.json >/dev/null
