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
runs="$base/design/runs"
reference="$runs/wire75-20261216T140658Z/08-openroad-detailedrouting-1/cmos_stage2.odb"
checkpoint="$runs/wire65-grt20-20261217T115958Z/02-openroad-stamidpnr-3/state_out.json"
resolved="$runs/wire65-grt20-20261217T115958Z/resolved.json"
source_odb=$(jq -er .odb "$checkpoint")
image=$(jq -er .image_id results/experiments/stage2-rodada-18-20261217/summary.json)
mount_path=/home/designer/shared/cmos-riscv

# Confere a configuração que produziu o layout de 65 µm.
jq -e '
    .GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH == 65 and
    .GRT_DESIGN_REPAIR_MAX_SLEW_PCT == 25 and
    .GRT_ADJUSTMENT == 0.2
' "$resolved" > /dev/null

mkdir -p build/openlane-stage2-eco
work=$(mktemp -d build/openlane-stage2-eco/rodada-19.XXXXXX)
design="$work/design"
mkdir -p "$work/eco" "$design/build"
cp -a -- "$base/design/rtl" "$base/design/openlane" "$design/"
cp -- "$base/design/build/official.hex" "$design/build/official.hex"
cp -- "$script_dir/guiar-clock.tcl" "$work/eco/"
# A configuração arquivada insere um ECO em _55711_/Y e chama o roteador
# de novo. Esta rodada altera os guias de clk_i antes do primeiro roteamento.
config="$design/openlane/cmos_stage2/config.json"
jq 'del(.meta.substituting_steps["+OpenROAD.DetailedRouting"],
        .meta.substituting_steps["+Odb.InsertECOBuffers"],
        .INSERT_ECO_BUFFERS)' "$config" > "$config.tmp"
mv -- "$config.tmp" "$config"
printf 'Diretório da rodada 19: %s\n' "$work"
printf 'Checkpoint antes do primeiro roteamento detalhado: %s\n' "$checkpoint"

eco_path="$mount_path/$work/eco"
run_openroad() {
    local action=$1 input=$2
    docker run --rm --pull never --entrypoint /bin/bash \
        --user "$(id -u):$(id -g)" --group-add 1000 --env HOME=/home/designer \
        --env PDK=sky130A --env PDK_ROOT=/opt/pdks \
        --env "ROUND19_MODE=$action" --env "ROUND19_ODB=$input" \
        --env "ROUND19_GUIDES=$eco_path/guias-clk_i.txt" --env "ROUND19_OUTPUT=$eco_path" \
        --mount "type=bind,source=$PWD,target=$mount_path" --workdir "$mount_path" "$image" \
        -lc 'exec /nix/store/c4zxmi7w55jnz305yqc4407n4426zj7s-openroad-2026-02-17/bin/openroad -no_splash -exit "$ROUND19_OUTPUT/guiar-clock.tcl"'
}

{
    run_openroad export "$mount_path/$reference"
    run_openroad apply "$source_odb"
} 2>&1 | tee "$work/eco.log"

# Preserva as métricas e os demais arquivos do checkpoint.
eco_state="$work/state-after-eco.json"
jq --arg eco "$eco_path" '
    .odb = ($eco + "/cmos_stage2.odb")
    | .def = ($eco + "/cmos_stage2.def")
' "$checkpoint" > "$eco_state"

flow_args=(
    --design-dir "$mount_path/$design"
    --with-initial-state "$mount_path/$eco_state"
    --from OpenROAD.DetailedRouting --run-tag run --jobs 2 --hide-progress-bar
    --override-config GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH=65
    --override-config GRT_DESIGN_REPAIR_MAX_SLEW_PCT=25
    --override-config GRT_ADJUSTMENT=0.20
)
if [[ "$mode" == preflight ]]; then
    flow_args+=(--reproducible OpenROAD.DetailedRouting)
fi

export UNICCASS_DOCKER_IMAGE="$image"
bash scripts/openlane/environment.sh flow "${flow_args[@]}" \
    "$mount_path/$design/openlane/cmos_stage2/config.json" \
    2>&1 | tee "$work/console.log"

if [[ "$mode" == run ]]; then
    bash scripts/openlane/environment.sh stage2-gl \
        "$mount_path/$design/runs/run/final/nl/cmos_stage2.nl.v" \
        "$mount_path/tb/integration/tb_stage2.sv" \
        2>&1 | tee "$work/gate-level.log"
fi
