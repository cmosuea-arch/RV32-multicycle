#!/usr/bin/env bash
set -euo pipefail

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
cd "$script_dir/../../.."

mode=${1:-run}
case "$mode" in
    run|preflight) ;;
    *) printf 'Uso: %s [run|preflight]\n' "$0" >&2; exit 2 ;;
esac

base=build/openlane-stage2/20261216T111746181228Z
reference=results/experiments/stage2-rodada-16-20261216
mount_path=/home/designer/shared/cmos-riscv
checkpoint="$base/design/runs/wire75-20261216T140658Z/05-openroad-stamidpnr-3/state_out.json"
source_odb=$(jq -er .odb "$checkpoint")
source_netlist=$(jq -er .nl "$checkpoint")
image=$(jq -er .image_id "$reference/summary.json")

# Confere a rede de capacitância no checkpoint antes de programar o ECO.
python3 - "${source_netlist#"$mount_path/"}" <<'PY'
import re
import sys
from pathlib import Path

netlist = Path(sys.argv[1]).read_text()
for master, instance, pin in (
    ("clkdlybuf4s25_1", "wire37493", "X"),
    ("or4_2", "_50180_", "D"),
):
    cell = re.search(rf"\bsky130_fd_sc_hd__{master}\s+{instance}\s*\((.*?)\);", netlist, re.S)
    if cell is None or not re.search(rf"\.{pin}\(net37493\)", cell[1]):
        raise SystemExit(f"Checkpoint divergente em {instance}/{pin}")
PY

mkdir -p build/openlane-stage2-eco
work=$(mktemp -d build/openlane-stage2-eco/rodada-17.XXXXXX)
design="$work/design"
mkdir -p "$design/build" "$work/eco"
cp -a -- "$base/design/rtl" "$base/design/openlane" "$design/"
cp -- "$base/design/build/official.hex" "$design/build/official.hex"

# O ECO sem placement usa o ponto médio entre o driver e sua única carga.
jq -e --arg rom "$mount_path/$design/build/official.hex" '
    select(.GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH == 75
           and .GRT_DESIGN_REPAIR_MAX_SLEW_PCT == 25
           and .GRT_RESIZER_HOLD_SLACK_MARGIN == 0.35
           and ([.INSERT_ECO_BUFFERS[].target] == ["_55711_/Y"]))
    | .SYNTH_PARAMETERS = ["ROM_FILE=\"" + $rom + "\""]
    | .meta.substituting_steps = ({
        "OpenROAD.GlobalRouting": null,
        "-OpenROAD.DetailedRouting": "OpenROAD.GlobalRouting"
      } + .meta.substituting_steps)
    | .INSERT_ECO_BUFFERS += [{"target": "wire37493/X", "buffer": "sky130_fd_sc_hd__buf_2"}]
' "$reference/config/source.json" > "$design/openlane/cmos_stage2/config.json"
cp -- "$script_dir/../rodada-14/redimensionar.tcl" "$work/eco/redimensionar.tcl"
printf 'Diretório da rodada 17: %s\n' "$work"

eco_path="$mount_path/$work/eco"
docker run --rm --pull never --entrypoint /bin/bash \
    --user "$(id -u):$(id -g)" --group-add 1000 \
    --env HOME=/home/designer --env PDK=sky130A --env PDK_ROOT=/opt/pdks \
    --env "ROUND14_SOURCE_ODB=$source_odb" --env "ROUND14_OUTPUT=$eco_path" \
    --env 'ECO_BUFFER_RESIZES={fanout104 net105 net104} {fanout10672 net48058 net10672}' \
    --mount "type=bind,source=$PWD,target=$mount_path" \
    --workdir "$mount_path" "$image" \
    -lc 'exec /nix/store/c4zxmi7w55jnz305yqc4407n4426zj7s-openroad-2026-02-17/bin/openroad -exit -no_splash "$ROUND14_OUTPUT/redimensionar.tcl"' \
    2>&1 | tee "$work/eco.log"

for name in fanout104 fanout10672; do
    grep -Eq "^ +sky130_fd_sc_hd__buf_2 +$name[[:space:]]*\\(" "$work/eco/cmos_stage2.nl.v"
done

eco_state="$work/state-after-eco.json"
jq --arg eco "$eco_path" '
    .odb = ($eco + "/cmos_stage2.odb")
    | .def = ($eco + "/cmos_stage2.def")
    | .nl = ($eco + "/cmos_stage2.nl.v")
    | .pnl = ($eco + "/cmos_stage2.pnl.v")
' "$checkpoint" > "$eco_state"

export UNICCASS_DOCKER_IMAGE="$image"
flow_args=(
    --design-dir "$mount_path/$design"
    --with-initial-state "$mount_path/$eco_state"
    --from OpenROAD.GlobalRouting --run-tag run --jobs 2 --hide-progress-bar
)
if [[ "$mode" == preflight ]]; then
    flow_args+=(--reproducible OpenROAD.GlobalRouting)
fi

bash scripts/openlane/environment.sh flow "${flow_args[@]}" \
    "$mount_path/$design/openlane/cmos_stage2/config.json" \
    2>&1 | tee "$work/console.log"

if [[ "$mode" == run ]]; then
    netlist="$design/runs/run/final/nl/cmos_stage2.nl.v"
    grep -Eq '^ +sky130_fd_sc_hd__buf_2 +eco_buffer_1[[:space:]]*\(' "$netlist"
    bash scripts/openlane/environment.sh stage2-gl \
        "$mount_path/$netlist" "$mount_path/tb/integration/tb_stage2.sv" \
        2>&1 | tee "$work/gate-level.log"
fi
