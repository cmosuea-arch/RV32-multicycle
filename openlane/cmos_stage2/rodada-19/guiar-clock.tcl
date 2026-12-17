proc box_coordinates {box} {
    return [list [$box xMin] [$box yMin] [$box xMax] [$box yMax]]
}

proc clock_connections {block net} {
    set pins {}
    foreach port [$net getBTerms] {
        lappend pins [list port [$port getName] [box_coordinates [$port getBBox]]]
    }
    foreach terminal [$net getITerms] {
        set instance [$terminal getInst]
        lappend pins [list cell [[$instance getMaster] getName] \
                          [[$terminal getMTerm] getName] \
                          [$instance getLocation] [$instance getOrient]]
    }
    return [list [$block getDbUnitsPerMicron] [box_coordinates [$block getDieArea]] \
                 [$net getSigType] [[$net getNonDefaultRule] getName] [lsort $pins]]
}

read_db $::env(ROUND19_ODB)
set block [ord::get_db_block]
set clock [$block findNet clk_i]
if {$clock eq "NULL" || [$clock getSigType] ne "CLOCK" ||
    [$clock getNonDefaultRule] eq "NULL"} {
    error "O checkpoint precisa conter clk_i com a regra de clock."
}
set signature [clock_connections $block $clock]
set guides [$clock getGuides]

if {$::env(ROUND19_MODE) eq "export"} {
    if {[$clock getWire] eq "NULL"} {
        error "A referência de 75 µm precisa conter clk_i roteada."
    }
    set collected {}
    foreach guide $guides {
        set layer [[$guide getLayer] getName]
        set via_layer [$guide getViaLayer]
        if {$via_layer ne "NULL"} {
            set via_layer [$via_layer getName]
        }
        lappend collected [list $layer $via_layer [box_coordinates [$guide getBox]] \
                                [$guide isCongested] [$guide isJumper] [$guide isConnectedToTerm]]
    }
    if {[llength $collected] == 0} {
        error "A referência de 75 µm está sem guias de clk_i."
    }
    set file [open $::env(ROUND19_GUIDES) w]
    puts $file [list $signature $collected]
    close $file
    puts "Guias extraídos para clk_i: [llength $collected]."
    exit
}

if {[$clock getWire] ne "NULL" || [llength $guides] == 0} {
    error "Use o checkpoint após o roteamento global e antes do roteamento detalhado."
}
set file [open $::env(ROUND19_GUIDES) r]
lassign [read $file] reference_signature reference_guides
close $file
if {$signature ne $reference_signature || [llength $reference_guides] == 0} {
    error "Os pinos, a geometria ou a regra de clk_i divergem da referência de 75 µm."
}

set tech [[ord::get_db] getTech]
foreach guide $guides {
    odb::dbGuide_destroy $guide
}
foreach guide $reference_guides {
    lassign $guide layer_name via_name bounds congested jumper connected
    set layer [$tech findLayer $layer_name]
    set via_layer "NULL"
    if {$via_name ne "NULL"} {
        set via_layer [$tech findLayer $via_name]
        if {$via_layer eq "NULL"} {
            error "Camada de via ausente: $via_name."
        }
    }
    if {$layer eq "NULL"} {
        error "Camada de roteamento ausente: $layer_name."
    }
    set box [odb::new_Rect {*}$bounds]
    set placed [odb::dbGuide_create $clock $layer $via_layer $box $congested]
    $placed setIsJumper $jumper
    $placed setIsConnectedToTerm $connected
    odb::delete_Rect $box
}
if {[llength [$clock getGuides]] != [llength $reference_guides] ||
    [clock_connections $block $clock] ne $signature} {
    error "Falha ao preparar a troca dos guias de clk_i."
}

puts "Guias de clk_i substituídos antes do roteamento detalhado: [llength $guides] -> [llength $reference_guides]."
write_db "$::env(ROUND19_OUTPUT)/cmos_stage2.odb"
write_def "$::env(ROUND19_OUTPUT)/cmos_stage2.def"
