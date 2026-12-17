set library "sky130_fd_sc_hd"
read_liberty "$::env(PDK_ROOT)/$::env(PDK)/libs.ref/$library/lib/${library}__tt_025C_1v80.lib"
read_db $::env(ROUND14_SOURCE_ODB)

set block [ord::get_db_block]
set old_master sky130_fd_sc_hd__buf_1
set new_master [[ord::get_db] findMaster sky130_fd_sc_hd__buf_2]
if {$new_master eq "NULL"} {
    error "Célula sky130_fd_sc_hd__buf_2 ausente no banco da 12ª rodada."
}

set targets {
    {fanout6393 net6395 net6393}
    {fanout5342 net5343 net5342}
}
if {[info exists ::env(ECO_BUFFER_RESIZES)]} {
    set targets $::env(ECO_BUFFER_RESIZES)
}
foreach target $targets {
    lassign $target name input_net output_net
    set instance [$block findInst $name]
    if {$instance eq "NULL" || [[$instance getMaster] getName] ne $old_master} {
        error "A instância $name diverge da netlist de referência."
    }
    foreach pin {A X} expected_net [list $input_net $output_net] {
        set terminal [$instance findITerm $pin]
        if {$terminal eq "NULL" || [$terminal getNet] eq "NULL" ||
            [[$terminal getNet] getName] ne $expected_net} {
            error "Conexão inesperada em $name/$pin."
        }
    }
}

foreach target $targets {
    lassign $target name input_net output_net
    set instance [$block findInst $name]
    if {![$instance swapMaster $new_master]} {
        error "Falha ao redimensionar $name."
    }
    puts "ECO $name: $old_master -> [$new_master getName]"
}

if {[catch {check_placement} placement_error]} {
    puts $placement_error

    # Preserva a orientação original de células que permanecem na mesma linha.
    set original {}
    foreach instance [$block getInsts] {
        lassign [$instance getLocation] x y
        dict set original $instance [list $y [$instance getOrient]]
    }
    detailed_placement
    dict for {instance saved} $original {
        lassign $saved original_y original_orient
        lassign [$instance getLocation] x y
        if {$y == $original_y && [$instance getOrient] ne $original_orient} {
            $instance setOrient $original_orient
            $instance setLocation $x $y
        }
    }
    check_placement
}
set output $::env(ROUND14_OUTPUT)
write_db "$output/cmos_stage2.odb"
write_def "$output/cmos_stage2.def"
write_verilog "$output/cmos_stage2.nl.v"
write_verilog -include_pwr_gnd "$output/cmos_stage2.pnl.v"
