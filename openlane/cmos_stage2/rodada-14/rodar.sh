#!/usr/bin/env bash
set -euo pipefail

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
cd "$script_dir/../../.."

mode=${1:-run}
case "$mode" in
    run|preflight|resume) ;;
    *) printf 'Uso: %s [run|preflight|resume DIRETORIO]\n' "$0" >&2; exit 2 ;;
esac

base=build/openlane-stage2/20261214T200920954882Z
checkout_mount=/home/designer/shared/cmos-riscv
checkpoint="$base/design/runs/run/45-openroad-stamidpnr-3/state_out.json"
source_odb=$(jq -er .odb "$checkpoint")
image=$(jq -er .image_id "$base/summary.json")

export UNICCASS_DOCKER_IMAGE="$image"

check_netlist() {
    local run_tag=$1
    bash scripts/openlane/environment.sh stage2-gl \
        "$checkout_mount/$design/runs/$run_tag/final/nl/cmos_stage2.nl.v" \
        "$checkout_mount/tb/integration/tb_stage2.sv" \
        2>&1 | tee "$work/gate-level.log"
}

if [[ "$mode" == resume ]]; then
    work=${2:?Informe o diretório da rodada interrompida.}
    design="$work/design"
    interrupted="$design/runs/run/16-openroad-irdropreport/state_out.json"
    resumed="$work/state-for-signoff.json"
    jq -e --slurpfile reference "$checkpoint" '
        $reference[0].metrics as $base
        | select(.metrics.design__die__area == $base.design__die__area
                 and .metrics.design__core__area == $base.design__core__area
                 and ($base.design__die__bbox | type) == "string"
                 and ($base.design__core__bbox | type) == "string")
        | .metrics.design__die__bbox = $base.design__die__bbox
        | .metrics.design__core__bbox = $base.design__core__bbox
    ' "$interrupted" > "$resumed"

    bash scripts/openlane/environment.sh flow \
        --design-dir "$checkout_mount/$design" \
        --with-initial-state "$checkout_mount/$resumed" \
        --from Magic.StreamOut --run-tag signoff --jobs 2 --hide-progress-bar \
        "$checkout_mount/$design/openlane/cmos_stage2/config.json" \
        2>&1 | tee "$work/signoff.log"

    check_netlist signoff
    exit
fi

mkdir -p build/openlane-stage2-eco
work=$(mktemp -d build/openlane-stage2-eco/rodada-14.XXXXXX)
design="$work/design"
mkdir -p "$design" "$work/eco"
cp -a -- "$base/design/rtl" "$base/design/openlane" "$design/"
mkdir -p "$design/build"
cp -- "$base/design/build/official.hex" "$design/build/official.hex"

jq -e '
  select(.GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH == 125 and
         .GRT_DESIGN_REPAIR_MAX_SLEW_PCT == 27 and
         .INSERT_ECO_BUFFERS[0].target == "_55711_/Y")
  | .meta.substituting_steps = ({
      "OpenROAD.GlobalRouting": null,
      "-OpenROAD.DetailedRouting": "OpenROAD.GlobalRouting"
    } + .meta.substituting_steps)
' "$base/design/openlane/cmos_stage2/config.json" > "$design/openlane/cmos_stage2/config.json"
cp -- "$script_dir/redimensionar.tcl" "$work/eco/redimensionar.tcl"
printf 'Diretório da rodada 14: %s\n' "$work"

docker run --rm --pull never --entrypoint /bin/bash \
    --user "$(id -u):$(id -g)" --group-add 1000 \
    --env HOME=/home/designer --env PDK=sky130A --env PDK_ROOT=/opt/pdks \
    --env "ROUND14_SOURCE_ODB=$source_odb" \
    --env "ROUND14_OUTPUT=$checkout_mount/$work/eco" \
    --mount "type=bind,source=$PWD,target=$checkout_mount" \
    --workdir "$checkout_mount" "$image" \
    -lc 'exec /nix/store/c4zxmi7w55jnz305yqc4407n4426zj7s-openroad-2026-02-17/bin/openroad -exit -no_splash "$ROUND14_OUTPUT/redimensionar.tcl"' \
    2>&1 | tee "$work/eco.log"

for name in fanout6393 fanout5342; do
    grep -Eq "^ +sky130_fd_sc_hd__buf_2 +$name[[:space:]]*\\(" "$work/eco/cmos_stage2.nl.v"
done

eco_path="$checkout_mount/$work/eco"
eco_state="$work/state-after-eco.json"
# Um estado único preserva as métricas do checkpoint e troca apenas os arquivos afetados pelo ECO.
jq --arg eco "$eco_path" '
    .odb = ($eco + "/cmos_stage2.odb")
    | .def = ($eco + "/cmos_stage2.def")
    | .nl = ($eco + "/cmos_stage2.nl.v")
    | .pnl = ($eco + "/cmos_stage2.pnl.v")
' "$checkpoint" > "$eco_state"

flow_args=(
    --design-dir "$checkout_mount/$design"
    --with-initial-state "$checkout_mount/$eco_state"
    --from OpenROAD.GlobalRouting --run-tag run --jobs 2 --hide-progress-bar
)
if [[ "$mode" == preflight ]]; then
    flow_args+=(--reproducible OpenROAD.GlobalRouting)
fi

bash scripts/openlane/environment.sh flow "${flow_args[@]}" \
    "$checkout_mount/$design/openlane/cmos_stage2/config.json" \
    2>&1 | tee "$work/console.log"

if [[ "$mode" == run ]]; then
    check_netlist run
fi
