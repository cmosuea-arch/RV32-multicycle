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
reference=results/experiments/stage2-rodada-19-20261217
initial="$runs/run/40-openroad-checkantennas/state_out.json"
baseline_antenna="$runs/wire65-20261217T111350Z/03-openroad-repairantennas/state_out.json"
baseline_timing="$runs/wire65-grt20-20261217T115958Z/02-openroad-stamidpnr-3/state_out.json"
mount_path=/home/designer/shared/cmos-riscv
image=$(jq -er .image_id "$reference/summary.json")

# Reproduz a sequência da 19ª: reparo inicial com GRT 0,30 e timing com 0,20.
jq -e '
    .GRT_ADJUSTMENT == 0.3 and
    .GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH == 65 and
    .GRT_DESIGN_REPAIR_MAX_SLEW_PCT == 25 and
    .GRT_DESIGN_REPAIR_MAX_CAP_PCT == 20
' "$runs/wire65-20261217T111350Z/01-openroad-repairdesignpostgrt/config.json" >/dev/null
jq -e '
    .GRT_ADJUSTMENT == 0.2 and
    .GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH == 65 and
    .GRT_DESIGN_REPAIR_MAX_SLEW_PCT == 25 and
    .GRT_DESIGN_REPAIR_MAX_CAP_PCT == 20
' "$reference/run/resolved.json" >/dev/null
cmp -- "$base/design/build/official.hex" build/official.hex

mkdir -p build/openlane-stage2-eco
work=$(mktemp -d build/openlane-stage2-eco/rodada-20.XXXXXX)
design="$work/design"
mkdir -p "$work/eco" "$design/build"
cp -a -- "$base/design/rtl" "$base/design/openlane" "$design/"
cp -- "$base/design/build/official.hex" "$design/build/official.hex"
cp -- "$script_dir/../rodada-19/guiar-clock.tcl" "$work/eco/"
cp -- "$reference/config/guias-clk_i.txt" "$work/eco/"

# A configuração da 19ª contém apenas o roteamento detalhado normal.
config="$design/openlane/cmos_stage2/config.json"
jq --arg rom "$mount_path/$design/build/official.hex" '
    .GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH = 65
    | .GRT_DESIGN_REPAIR_MAX_SLEW_PCT = 27
    | .GRT_DESIGN_REPAIR_MAX_CAP_PCT = 20
    | .GRT_ADJUSTMENT = 0.20
    | .SYNTH_PARAMETERS |= map(
        if startswith("ROM_FILE=") then "ROM_FILE=\"" + $rom + "\"" else . end
    )
' "$reference/config/source-before-overrides.json" > "$config"

printf 'Diretório da rodada 20: %s\n' "$work"
printf 'Checkpoint inicial: %s\n' "$initial"
printf 'Parâmetros: fio 65 µm, margem slew 27%%, margem cap 20%%.\n'
trap 'printf "Rodada 20 interrompida. Consulte os logs e checkpoints em %s.\n" "$work" >&2' ERR

export UNICCASS_DOCKER_IMAGE="$image"
flow() {
    local tag=$1 checkpoint=$2 adjustment=$3 from=$4
    shift 4
    bash scripts/openlane/environment.sh flow \
        --design-dir "$mount_path/$design" \
        --with-initial-state "$mount_path/$checkpoint" \
        --from "$from" --run-tag "$tag" --jobs 2 --hide-progress-bar \
        --override-config "GRT_ADJUSTMENT=$adjustment" \
        "$@" "$mount_path/$config"
}

step_state() {
    local tag=$1 step=$2
    local states=("$design/runs/$tag/"*-"$step"/state_out.json)
    if [[ ${#states[@]} -ne 1 || ! -f "${states[0]}" ]]; then
        printf 'Checkpoint não encontrado ou ambíguo: %s/%s\n' "$tag" "$step" >&2
        return 1
    fi
    printf '%s\n' "${states[0]}"
}

if [[ "$mode" == preflight ]]; then
    # Usa os checkpoints da referência para validar a entrada de cada fase.
    flow preparo "$initial" 0.30 OpenROAD.RepairDesignPostGRT \
        --reproducible OpenROAD.RepairDesignPostGRT 2>&1 | tee "$work/repair.log"
    flow timing "$baseline_antenna" 0.20 OpenROAD.ResizerTimingPostGRT \
        --reproducible OpenROAD.ResizerTimingPostGRT 2>&1 | tee "$work/timing.log"
    routing_state="$baseline_timing"
else
    # Reexecuta o estágio em que o resizer consome a margem de slew.
    flow preparo "$initial" 0.30 OpenROAD.RepairDesignPostGRT \
        --to OpenROAD.RepairAntennas 2>&1 | tee "$work/repair.log"
    antenna_state=$(step_state preparo openroad-repairantennas)
    flow timing "$antenna_state" 0.20 OpenROAD.ResizerTimingPostGRT \
        --to OpenROAD.STAMidPNR-3 2>&1 | tee "$work/timing.log"
    routing_state=$(step_state timing openroad-stamidpnr-3)
fi

printf 'Checkpoint anterior ao roteamento detalhado: %s\n' "$routing_state"
source_odb=$(jq -er .odb "$routing_state")
eco_path="$mount_path/$work/eco"

# O Tcl da 19ª confere os terminais, suas posições, a geometria e a regra NDR.
# Em caso de divergência, preserva o novo checkpoint para revisão dos guias.
docker run --rm --pull never --entrypoint /bin/bash \
    --user "$(id -u):$(id -g)" --group-add 1000 --env HOME=/home/designer \
    --env PDK=sky130A --env PDK_ROOT=/opt/pdks \
    --env ROUND19_MODE=apply --env "ROUND19_ODB=$source_odb" \
    --env "ROUND19_GUIDES=$eco_path/guias-clk_i.txt" --env "ROUND19_OUTPUT=$eco_path" \
    --mount "type=bind,source=$PWD,target=$mount_path" --workdir "$mount_path" "$image" \
    -lc 'exec /nix/store/c4zxmi7w55jnz305yqc4407n4426zj7s-openroad-2026-02-17/bin/openroad -no_splash -exit "$ROUND19_OUTPUT/guiar-clock.tcl"' \
    2>&1 | tee "$work/eco.log"

eco_state="$work/state-after-eco.json"
jq --arg eco "$eco_path" '
    .odb = ($eco + "/cmos_stage2.odb")
    | .def = ($eco + "/cmos_stage2.def")
' "$routing_state" > "$eco_state"

# Retoma o primeiro roteamento detalhado e executa todo o signoff subsequente.
if [[ "$mode" == preflight ]]; then
    flow run "$eco_state" 0.20 OpenROAD.DetailedRouting \
        --reproducible OpenROAD.DetailedRouting 2>&1 | tee "$work/console.log"
    printf 'PASS preparação da rodada 20.\n'
else
    flow run "$eco_state" 0.20 OpenROAD.DetailedRouting 2>&1 | tee "$work/console.log"
    bash scripts/openlane/environment.sh stage2-gl \
        "$mount_path/$design/runs/run/final/nl/cmos_stage2.nl.v" \
        "$mount_path/tb/integration/tb_stage2.sv" \
        2>&1 | tee "$work/gate-level.log"
    printf 'PASS fluxo e simulação da rodada 20. Diretório: %s\n' "$work"
fi
