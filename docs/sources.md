# Sources of the physical values

Every value of Filaire that describes the real world (a cable's diameter and
weight, a stiffness, a friction, a connector's dimensions) names its source
below: a manufacturer's datasheet of a cable of that kind, an engineering
table, or, where none was found, an estimate with what it rests on. Where a
source gives a range, the value lies within it, and so does every cable the
generator draws (`tests/test_sources.py`).

A preset is a kind of cable, not a product: its source is the datasheet of one
or two common cables of that kind (an H05VV-F 3G0.75 mm² cord for the C13
power cord, an RG-58 C/U for the BNC lead). Where a datasheet gives a single,
approximate weight, the range it allows is read as that weight ± 10 %. No
datasheet gives a cable's bending stiffness: every modulus is an estimate, and
nothing is calibrated (see [Checking a preset against a real
cable](physics.md#checking-a-preset-against-a-real-cable)).

Each connector family keeps the published figures it uses and the dimensions
that are not from a source in `filaire/connectors.py`; the second table lists
them, and [Connectors](connectors.md) describes each family.

The tables are written from `filaire/sources.py`
(`python -m filaire.sources`).

Part of the [Filaire](../README.md) documentation.

<!-- sources: begin -->
| Value | | Unit | Range the source gives | Source |
|---|---|---|---|---|
| `PRESETS.power_c13.profile.d` | 6.4 | mm | 6 to 7.6 | [h05vvf](#h05vvf) |
| `PRESETS.power_c13.linear_density.min` | 60 | g/m | 60 to 70 | [h05vvf](#h05vvf) |
| `PRESETS.power_c13.linear_density.max` | 70 | g/m | 60 to 70 | [h05vvf](#h05vvf) |
| `PRESETS.power_c13.youngs_modulus.min` | 60 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.power_c13.youngs_modulus.max` | 120 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.power_c13.tolerance` | 0.01 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.power_c13.lengths.1` | 1 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.power_c13.lengths.1.5` | 1.5 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.power_c13.lengths.1.8` | 1.8 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.power_c13.lengths.2` | 2 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.power_c7.profile.d` | 3.2 | mm | 3.2 to 3.9 | [h03vvh2f](#h03vvh2f) |
| `PRESETS.power_c7.linear_density.min` | 32 | g/m | 32 to 40 | [h03vvh2f](#h03vvh2f) |
| `PRESETS.power_c7.linear_density.max` | 40 | g/m | 32 to 40 | [h03vvh2f](#h03vvh2f) |
| `PRESETS.power_c7.youngs_modulus.min` | 50 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.power_c7.youngs_modulus.max` | 100 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.power_c7.tolerance` | 0.01 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.power_c7.lengths.1.5` | 1.5 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.power_c7.lengths.1.8` | 1.8 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.dc_barrel.profile.d` | 2.4 | mm |  | [thin_cord](#thin_cord) |
| `PRESETS.dc_barrel.linear_density.min` | 17 | g/m | to 28 | [thin_cord](#thin_cord) |
| `PRESETS.dc_barrel.linear_density.max` | 22 | g/m | to 28 | [thin_cord](#thin_cord) |
| `PRESETS.dc_barrel.youngs_modulus.min` | 50 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.dc_barrel.youngs_modulus.max` | 100 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.dc_barrel.tolerance` | 0.01 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.dc_barrel.lengths.1` | 1 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.dc_barrel.lengths.1.5` | 1.5 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.dc_barrel.lengths.1.8` | 1.8 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.usb_c.profile.d` | 4 | mm | 3.8 to 5.2 | [usb_c_cable](#usb_c_cable) |
| `PRESETS.usb_c.linear_density.min` | 20 | g/m | to 35.75 | [cable_weights](#cable_weights) |
| `PRESETS.usb_c.linear_density.max` | 30 | g/m | to 35.75 | [cable_weights](#cable_weights) |
| `PRESETS.usb_c.youngs_modulus.min` | 40 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.usb_c.youngs_modulus.max` | 90 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.usb_c.tolerance` | 0.01 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.usb_c.lengths.0.5` | 0.5 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.usb_c.lengths.1` | 1 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.usb_c.lengths.2` | 2 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.usb_micro.profile.d` | 3.5 | mm |  | [thin_cord](#thin_cord) |
| `PRESETS.usb_micro.linear_density.min` | 17 | g/m |  | [thin_cord](#thin_cord) |
| `PRESETS.usb_micro.linear_density.max` | 23 | g/m |  | [thin_cord](#thin_cord) |
| `PRESETS.usb_micro.youngs_modulus.min` | 40 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.usb_micro.youngs_modulus.max` | 90 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.usb_micro.tolerance` | 0.01 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.usb_micro.lengths.0.5` | 0.5 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.usb_micro.lengths.1` | 1 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.usb_micro.lengths.2` | 2 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.usb_a_to_c.profile.d` | 3.8 | mm |  | [thin_cord](#thin_cord) |
| `PRESETS.usb_a_to_c.linear_density.min` | 18 | g/m |  | [thin_cord](#thin_cord) |
| `PRESETS.usb_a_to_c.linear_density.max` | 26 | g/m |  | [thin_cord](#thin_cord) |
| `PRESETS.usb_a_to_c.youngs_modulus.min` | 40 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.usb_a_to_c.youngs_modulus.max` | 90 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.usb_a_to_c.tolerance` | 0.01 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.usb_a_to_c.lengths.1` | 1 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.usb_a_to_c.lengths.2` | 2 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.ethernet.profile.d` | 5.4 | mm | 5.2 to 5.6 | [telegaertner_cat6](#telegaertner_cat6) |
| `PRESETS.ethernet.linear_density.min` | 30 | g/m | 29.7 to 36.3 | [telegaertner_cat6](#telegaertner_cat6) |
| `PRESETS.ethernet.linear_density.max` | 36 | g/m | 29.7 to 36.3 | [telegaertner_cat6](#telegaertner_cat6) |
| `PRESETS.ethernet.youngs_modulus.min` | 80 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.ethernet.youngs_modulus.max` | 150 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.ethernet.tolerance` | 0.005 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.ethernet.lengths.0.5` | 0.5 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.ethernet.lengths.1` | 1 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.ethernet.lengths.2` | 2 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.ethernet.lengths.3` | 3 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.hdmi.profile.d` | 7.3 | mm | 7.1 to 7.5 | [hdmi_cable](#hdmi_cable) |
| `PRESETS.hdmi.linear_density.min` | 60 | g/m | to 75.67 | [cable_weights](#cable_weights) |
| `PRESETS.hdmi.linear_density.max` | 75 | g/m | to 75.67 | [cable_weights](#cable_weights) |
| `PRESETS.hdmi.youngs_modulus.min` | 80 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.hdmi.youngs_modulus.max` | 160 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.hdmi.tolerance` | 0.01 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.hdmi.lengths.1` | 1 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.hdmi.lengths.1.5` | 1.5 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.hdmi.lengths.2` | 2 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.audio_jack.profile.d` | 3.5 | mm |  | [thin_cord](#thin_cord) |
| `PRESETS.audio_jack.linear_density.min` | 12 | g/m |  | [thin_cord](#thin_cord) |
| `PRESETS.audio_jack.linear_density.max` | 20 | g/m |  | [thin_cord](#thin_cord) |
| `PRESETS.audio_jack.youngs_modulus.min` | 30 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.audio_jack.youngs_modulus.max` | 70 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.audio_jack.tolerance` | 0.01 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.audio_jack.lengths.0.5` | 0.5 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.audio_jack.lengths.1` | 1 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.audio_jack.lengths.2` | 2 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.xlr_mic.profile.d` | 6 | mm | 6 to 6.6 | [mic_cable](#mic_cable) |
| `PRESETS.xlr_mic.linear_density.min` | 40 | g/m | 40 to 56 | [mic_cable](#mic_cable) |
| `PRESETS.xlr_mic.linear_density.max` | 56 | g/m | 40 to 56 | [mic_cable](#mic_cable) |
| `PRESETS.xlr_mic.youngs_modulus.min` | 20 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.xlr_mic.youngs_modulus.max` | 50 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.xlr_mic.tolerance` | 0.01 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.xlr_mic.lengths.3` | 3 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.xlr_mic.lengths.5` | 5 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.xlr_mic.lengths.10` | 10 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.speaker_wire.profile.d` | 3 | mm | 2.6 to 3 | [speaker_cable](#speaker_cable) |
| `PRESETS.speaker_wire.linear_density.min` | 34 | g/m | 33.3 to 40.7 | [speaker_cable](#speaker_cable) |
| `PRESETS.speaker_wire.linear_density.max` | 40 | g/m | 33.3 to 40.7 | [speaker_cable](#speaker_cable) |
| `PRESETS.speaker_wire.youngs_modulus.min` | 40 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.speaker_wire.youngs_modulus.max` | 90 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.speaker_wire.tolerance` | 0.02 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.speaker_wire.lengths.2` | 2 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.speaker_wire.lengths.3` | 3 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.speaker_wire.lengths.5` | 5 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.m12_sensor.profile.d` | 4.5 | mm | 4.275 to 4.725 | [murr_m12](#murr_m12) |
| `PRESETS.m12_sensor.linear_density.min` | 28 | g/m | 27.6 to 36.3 | [murr_m12](#murr_m12) |
| `PRESETS.m12_sensor.linear_density.max` | 36 | g/m | 27.6 to 36.3 | [murr_m12](#murr_m12) |
| `PRESETS.m12_sensor.youngs_modulus.min` | 50 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.m12_sensor.youngs_modulus.max` | 100 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.m12_sensor.tolerance` | 0.01 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.m12_sensor.lengths.2` | 2 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.m12_sensor.lengths.5` | 5 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.m12_sensor.bend` | 22.5 | mm | 22.5 to | [sensor_bend](#sensor_bend) |
| `PRESETS.ribbon_idc.profile.pitch` | 1.27 | mm |  | [3m_3365](#3m_3365) |
| `PRESETS.ribbon_idc.profile.thickness` | 0.89 | mm | 0.89 to 0.89 | [3m_3365](#3m_3365) |
| `PRESETS.ribbon_idc.linear_density.min` | 17 | g/m | 17 to 22 | [hookup_wire](#hookup_wire) |
| `PRESETS.ribbon_idc.linear_density.max` | 22 | g/m | 17 to 22 | [hookup_wire](#hookup_wire) |
| `PRESETS.ribbon_idc.youngs_modulus.min` | 150 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.ribbon_idc.youngs_modulus.max` | 300 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.ribbon_idc.tolerance` | 0.02 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.ribbon_idc.lengths.0.15` | 0.15 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.ribbon_idc.lengths.0.3` | 0.3 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.ribbon_idc.lengths.0.5` | 0.5 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.can_bus.profile.d` | 8.4 | mm | 8.1 to 8.7 | [can_cable](#can_cable) |
| `PRESETS.can_bus.linear_density.min` | 68 | g/m | 68 to 80 | [can_cable](#can_cable) |
| `PRESETS.can_bus.linear_density.max` | 80 | g/m | 68 to 80 | [can_cable](#can_cable) |
| `PRESETS.can_bus.youngs_modulus.min` | 60 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.can_bus.youngs_modulus.max` | 120 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.can_bus.tolerance` | 0.01 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.can_bus.lengths.0.5` | 0.5 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.can_bus.lengths.1` | 1 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.can_bus.lengths.2` | 2 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.can_bus.lengths.5` | 5 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.da15.profile.d` | 6.9 | mm | 6.9 to 6.9 | [liycy](#liycy) |
| `PRESETS.da15.linear_density.min` | 77.4 | g/m | 77.4 to 94.6 | [liycy](#liycy) |
| `PRESETS.da15.linear_density.max` | 94.6 | g/m | 77.4 to 94.6 | [liycy](#liycy) |
| `PRESETS.da15.youngs_modulus.min` | 60 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.da15.youngs_modulus.max` | 120 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.da15.tolerance` | 0.01 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.da15.lengths.1` | 1 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.da15.lengths.2` | 2 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.da15.lengths.5` | 5 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.db25.profile.d` | 8.4 | mm | 8.4 to 8.4 | [liycy](#liycy) |
| `PRESETS.db25.linear_density.min` | 134.1 | g/m | 134.1 to 163.9 | [liycy](#liycy) |
| `PRESETS.db25.linear_density.max` | 163.9 | g/m | 134.1 to 163.9 | [liycy](#liycy) |
| `PRESETS.db25.youngs_modulus.min` | 60 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.db25.youngs_modulus.max` | 120 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.db25.tolerance` | 0.01 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.db25.lengths.1.8` | 1.8 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.db25.lengths.3` | 3 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.db25.lengths.5` | 5 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.vga.profile.d` | 9 | mm | 9 to 9 | [vga_cable](#vga_cable) |
| `PRESETS.vga.linear_density.min` | 84 | g/m | 84 to 95 | [vga_cable](#vga_cable) |
| `PRESETS.vga.linear_density.max` | 95 | g/m | 84 to 95 | [vga_cable](#vga_cable) |
| `PRESETS.vga.youngs_modulus.min` | 60 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.vga.youngs_modulus.max` | 120 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.vga.tolerance` | 0.01 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.vga.lengths.1` | 1 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.vga.lengths.1.8` | 1.8 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.vga.lengths.5` | 5 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.displayport.profile.d` | 7.3 | mm | 7.3 to 7.5 | [dp_cable](#dp_cable) |
| `PRESETS.displayport.linear_density.min` | 50 | g/m | to 61.33 | [dp_cable](#dp_cable) |
| `PRESETS.displayport.linear_density.max` | 60 | g/m | to 61.33 | [dp_cable](#dp_cable) |
| `PRESETS.displayport.youngs_modulus.min` | 80 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.displayport.youngs_modulus.max` | 160 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.displayport.tolerance` | 0.01 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.displayport.lengths.1` | 1 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.displayport.lengths.2` | 2 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.displayport.lengths.3` | 3 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.sata_data.profile.pitch` | 1.2 | mm |  | [sata_cable](#sata_cable) |
| `PRESETS.sata_data.profile.thickness` | 1.6 | mm |  | [sata_cable](#sata_cable) |
| `PRESETS.sata_data.linear_density.min` | 15 | g/m |  | [sata_cable](#sata_cable) |
| `PRESETS.sata_data.linear_density.max` | 22 | g/m |  | [sata_cable](#sata_cable) |
| `PRESETS.sata_data.youngs_modulus.min` | 100 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.sata_data.youngs_modulus.max` | 250 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.sata_data.tolerance` | 0.01 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.sata_data.lengths.0.5` | 0.5 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.sata_data.lengths.1` | 1 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.m8_sensor.profile.d` | 4.5 | mm | 4.275 to 4.725 | [murr_m8](#murr_m8) |
| `PRESETS.m8_sensor.linear_density.min` | 32.01 | g/m | 32.01 to 33 | [murr_m8](#murr_m8) |
| `PRESETS.m8_sensor.linear_density.max` | 33 | g/m | 32.01 to 33 | [murr_m8](#murr_m8) |
| `PRESETS.m8_sensor.youngs_modulus.min` | 50 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.m8_sensor.youngs_modulus.max` | 100 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.m8_sensor.tolerance` | 0.01 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.m8_sensor.lengths.2` | 2 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.m8_sensor.lengths.5` | 5 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.m8_sensor.bend` | 22.5 | mm | 22.5 to | [sensor_bend](#sensor_bend) |
| `PRESETS.servo_lead.profile.pitch` | 1.05 | mm |  | [hookup_wire](#hookup_wire) |
| `PRESETS.servo_lead.profile.thickness` | 1.05 | mm |  | [hookup_wire](#hookup_wire) |
| `PRESETS.servo_lead.linear_density.min` | 6 | g/m |  | [hookup_wire](#hookup_wire) |
| `PRESETS.servo_lead.linear_density.max` | 7.5 | g/m |  | [hookup_wire](#hookup_wire) |
| `PRESETS.servo_lead.youngs_modulus.min` | 30 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.servo_lead.youngs_modulus.max` | 60 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.servo_lead.tolerance` | 0.02 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.servo_lead.lengths.0.15` | 0.15 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.servo_lead.lengths.0.3` | 0.3 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.servo_lead.lengths.0.5` | 0.5 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.jumper_wire.profile.d` | 1.3 | mm |  | [hookup_wire](#hookup_wire) |
| `PRESETS.jumper_wire.linear_density.min` | 2.4 | g/m |  | [hookup_wire](#hookup_wire) |
| `PRESETS.jumper_wire.linear_density.max` | 2.9 | g/m |  | [hookup_wire](#hookup_wire) |
| `PRESETS.jumper_wire.youngs_modulus.min` | 30 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.jumper_wire.youngs_modulus.max` | 80 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.jumper_wire.tolerance` | 0.03 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.jumper_wire.lengths.0.1` | 0.1 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.jumper_wire.lengths.0.2` | 0.2 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.jumper_wire.lengths.0.3` | 0.3 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.battery_lead.profile.d` | 4 | mm | 3.5 to 4.1 | [silicone_wire](#silicone_wire) |
| `PRESETS.battery_lead.linear_density.min` | 66 | g/m | 65.4 to 98.2 | [silicone_wire](#silicone_wire) |
| `PRESETS.battery_lead.linear_density.max` | 80 | g/m | 65.4 to 98.2 | [silicone_wire](#silicone_wire) |
| `PRESETS.battery_lead.youngs_modulus.min` | 10 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.battery_lead.youngs_modulus.max` | 25 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.battery_lead.tolerance` | 0.03 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.battery_lead.lengths.0.1` | 0.1 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.battery_lead.lengths.0.15` | 0.15 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.battery_lead.lengths.0.3` | 0.3 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.balance_lead.profile.pitch` | 1.2 | mm |  | [hookup_wire](#hookup_wire) |
| `PRESETS.balance_lead.profile.thickness` | 1.2 | mm |  | [hookup_wire](#hookup_wire) |
| `PRESETS.balance_lead.linear_density.min` | 18 | g/m |  | [hookup_wire](#hookup_wire) |
| `PRESETS.balance_lead.linear_density.max` | 23 | g/m |  | [hookup_wire](#hookup_wire) |
| `PRESETS.balance_lead.youngs_modulus.min` | 10 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.balance_lead.youngs_modulus.max` | 25 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.balance_lead.tolerance` | 0.03 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.balance_lead.lengths.0.08` | 0.08 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.balance_lead.lengths.0.1` | 0.1 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.balance_lead.lengths.0.15` | 0.15 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.bnc_coax.profile.d` | 4.95 | mm | 4.83 to 5.07 | [rg58](#rg58) |
| `PRESETS.bnc_coax.linear_density.min` | 36 | g/m | 36 to 40 | [rg58](#rg58) |
| `PRESETS.bnc_coax.linear_density.max` | 40 | g/m | 36 to 40 | [rg58](#rg58) |
| `PRESETS.bnc_coax.youngs_modulus.min` | 150 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.bnc_coax.youngs_modulus.max` | 250 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.bnc_coax.tolerance` | 0.01 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.bnc_coax.lengths.0.5` | 0.5 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.bnc_coax.lengths.1` | 1 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.bnc_coax.lengths.2` | 2 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.bnc_coax.bend` | 25 | mm | 25 to | [rg58](#rg58) |
| `PRESETS.coiled_handset.profile.d` | 2.8 | mm |  | [thin_cord](#thin_cord) |
| `PRESETS.coiled_handset.linear_density.min` | 9 | g/m |  | [thin_cord](#thin_cord) |
| `PRESETS.coiled_handset.linear_density.max` | 12 | g/m |  | [thin_cord](#thin_cord) |
| `PRESETS.coiled_handset.youngs_modulus.min` | 30 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.coiled_handset.youngs_modulus.max` | 60 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.coiled_handset.tolerance` | 0.03 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.coiled_handset.lengths.0.25` | 0.25 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.coiled_handset.lengths.0.35` | 0.35 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.coiled_handset.coil.diameter` | 8.5 | mm |  | [coiled_cord](#coiled_cord) |
| `PRESETS.coiled_handset.coil.pitch` | 1.05 | × wire |  | [coiled_cord](#coiled_cord) |
| `PRESETS.coiled_handset.coil.leads.min` | 40 | mm |  | [coiled_cord](#coiled_cord) |
| `PRESETS.coiled_handset.coil.leads.max` | 80 | mm |  | [coiled_cord](#coiled_cord) |
| `PRESETS.fiber_fc.profile.d` | 3 | mm | 2.8 to 3.2 | [fiber_simplex](#fiber_simplex) |
| `PRESETS.fiber_fc.linear_density.min` | 9 | g/m | 9 to 10 | [fiber_simplex](#fiber_simplex) |
| `PRESETS.fiber_fc.linear_density.max` | 10 | g/m | 9 to 10 | [fiber_simplex](#fiber_simplex) |
| `PRESETS.fiber_fc.youngs_modulus.min` | 40 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.fiber_fc.youngs_modulus.max` | 90 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.fiber_fc.tolerance` | 0.01 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.fiber_fc.lengths.1` | 1 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.fiber_fc.lengths.2` | 2 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.fiber_fc.lengths.3` | 3 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.fiber_fc.bend` | 30 | mm | 30 to | [fiber_bend](#fiber_bend) |
| `PRESETS.fiber_lc.profile.d` | 2 | mm | 1.85 to 2.15 | [fiber_simplex_2mm](#fiber_simplex_2mm) |
| `PRESETS.fiber_lc.linear_density.min` | 3.6 | g/m | 3.6 to 4.4 | [fiber_simplex_2mm](#fiber_simplex_2mm) |
| `PRESETS.fiber_lc.linear_density.max` | 4.4 | g/m | 3.6 to 4.4 | [fiber_simplex_2mm](#fiber_simplex_2mm) |
| `PRESETS.fiber_lc.youngs_modulus.min` | 40 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.fiber_lc.youngs_modulus.max` | 90 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.fiber_lc.tolerance` | 0.01 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.fiber_lc.lengths.1` | 1 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.fiber_lc.lengths.2` | 2 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.fiber_lc.lengths.3` | 3 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.fiber_lc.bend` | 30 | mm | 30 to | [fiber_bend](#fiber_bend) |
| `PRESETS.fiber_sc.profile.d` | 3 | mm | 2.8 to 3.2 | [fiber_simplex](#fiber_simplex) |
| `PRESETS.fiber_sc.linear_density.min` | 9 | g/m | 9 to 10 | [fiber_simplex](#fiber_simplex) |
| `PRESETS.fiber_sc.linear_density.max` | 10 | g/m | 9 to 10 | [fiber_simplex](#fiber_simplex) |
| `PRESETS.fiber_sc.youngs_modulus.min` | 40 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.fiber_sc.youngs_modulus.max` | 90 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.fiber_sc.tolerance` | 0.01 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.fiber_sc.lengths.1` | 1 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.fiber_sc.lengths.2` | 2 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.fiber_sc.lengths.3` | 3 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.fiber_sc.bend` | 30 | mm | 30 to | [fiber_bend](#fiber_bend) |
| `PRESETS.fiber_st.profile.d` | 3 | mm | 2.8 to 3.2 | [fiber_simplex](#fiber_simplex) |
| `PRESETS.fiber_st.linear_density.min` | 9 | g/m | 9 to 10 | [fiber_simplex](#fiber_simplex) |
| `PRESETS.fiber_st.linear_density.max` | 10 | g/m | 9 to 10 | [fiber_simplex](#fiber_simplex) |
| `PRESETS.fiber_st.youngs_modulus.min` | 40 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.fiber_st.youngs_modulus.max` | 90 | MPa |  | [stiffness](#stiffness) |
| `PRESETS.fiber_st.tolerance` | 0.01 |  |  | [length_tolerance](#length_tolerance) |
| `PRESETS.fiber_st.lengths.1` | 1 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.fiber_st.lengths.2` | 2 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.fiber_st.lengths.3` | 3 | m |  | [retail_lengths](#retail_lengths) |
| `PRESETS.fiber_st.bend` | 30 | mm | 30 to | [fiber_bend](#fiber_bend) |
| `POISSON` | 0.45 |  |  | [poisson](#poisson) |
| `JACKETS.pvc.friction` | 0.6 |  | 0.6 to 0.7 | [friction_table](#friction_table) |
| `JACKETS.pvc.restitution` | 0.1 |  |  | [restitution](#restitution) |
| `JACKETS.tpe.friction` | 0.7 |  | 0.6 to 0.7 | [friction_table](#friction_table) |
| `JACKETS.tpe.restitution` | 0.15 |  |  | [restitution](#restitution) |
| `JACKETS.pur.friction` | 0.5 |  | to 0.6 | [pur_friction](#pur_friction) |
| `JACKETS.pur.restitution` | 0.1 |  |  | [restitution](#restitution) |
| `JACKETS.lszh.friction` | 0.6 |  | 0.6 to 0.7 | [friction_table](#friction_table) |
| `JACKETS.lszh.restitution` | 0.1 |  |  | [restitution](#restitution) |
| `JACKETS.silicone.friction` | 0.9 |  | 0.85 to 0.95 | [friction_table](#friction_table) |
| `JACKETS.silicone.restitution` | 0.1 |  |  | [restitution](#restitution) |
| `CONNECTOR_FRICTION` | 0.4 |  | 0.3 to 0.4 | [friction_table](#friction_table) |
| `CONNECTOR_RESTITUTION` | 0.2 |  |  | [restitution](#restitution) |
| `leadin.SIZE` | 0.5 | mm |  | [lead_in](#lead_in) |
| `leadin.SLOPE` | 2 |  |  | [lead_in](#lead_in) |
| `cable.STRIP_INSULATION` | 12 | mm |  | [strip](#strip) |
| `cable.STRIP_COPPER` | 6 | mm |  | [strip](#strip) |
| `cable.BEND` | 4 | × width | 4 to 4 | [bend_radius](#bend_radius) |
| `CONNECTORS.usb_c.density` | 1400 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.usb_c.clearance` | 0.05 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.usb_c.clearance_width` | 0.045 | mm | 0.035 to 0.075 | [usb_c_receptacle](#usb_c_receptacle) |
| `CONNECTORS.usb_c.clearance_height` | 0.08 | mm | 0.06 to 0.1 | [usb_c_receptacle](#usb_c_receptacle) |
| `CONNECTORS.usb_c.mating.insertion.min` | 5 | N |  | [usb_c_mating](#usb_c_mating) |
| `CONNECTORS.usb_c.mating.insertion.max` | 20 | N |  | [usb_c_mating](#usb_c_mating) |
| `CONNECTORS.usb_c.mating.extraction.min` | 8 | N |  | [usb_c_mating](#usb_c_mating) |
| `CONNECTORS.usb_c.mating.extraction.max` | 20 | N |  | [usb_c_mating](#usb_c_mating) |
| `CONNECTORS.usb_a.density` | 1400 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.usb_a.clearance` | 0.08 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.usb_a.clearance_width` | 0.25 | mm | 0.2 to 0.3 | [usb_a_interface](#usb_a_interface) |
| `CONNECTORS.usb_a.clearance_height` | 0.31 | mm | 0.26 to 0.36 | [usb_a_interface](#usb_a_interface) |
| `CONNECTORS.usb_a.mating.insertion.max` | 35 | N |  | [usb_a_mating](#usb_a_mating) |
| `CONNECTORS.usb_a.mating.extraction.min` | 10 | N |  | [usb_a_mating](#usb_a_mating) |
| `CONNECTORS.usb_a.mating.extraction.max` | 35 | N |  | [usb_a_mating](#usb_a_mating) |
| `CONNECTORS.hdmi_a.density` | 1400 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.hdmi_a.clearance` | 0.05 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.hdmi_a.clearance_width` | 0.05 | mm | 0.05 to 0.05 | [hdmi_interface](#hdmi_interface) |
| `CONNECTORS.hdmi_a.clearance_height` | 0.05 | mm | 0.05 to 0.05 | [hdmi_interface](#hdmi_interface) |
| `CONNECTORS.hdmi_a.mating.insertion.max` | 44.1 | N |  | [hdmi_mating](#hdmi_mating) |
| `CONNECTORS.hdmi_a.mating.extraction.min` | 9.8 | N |  | [hdmi_mating](#hdmi_mating) |
| `CONNECTORS.hdmi_a.mating.extraction.max` | 38.2 | N |  | [hdmi_mating](#hdmi_mating) |
| `CONNECTORS.rj45.density` | 1400 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.rj45.clearance` | 0.1 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.rj45.mating.insertion.max` | 22 | N |  | [rj45_mating](#rj45_mating) |
| `CONNECTORS.rj45.mating.extraction.max` | 9.8 | N |  | [rj45_mating](#rj45_mating) |
| `CONNECTORS.rj45.mating.latched_min` | 89 | N |  | [rj45_mating](#rj45_mating) |
| `CONNECTORS.rj9.density` | 1400 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.rj9.clearance` | 0.1 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.jack35.density` | 1400 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.jack35.clearance` | 0.05 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.jack35.clearance_width` | 0.05 | mm | 0.05 to 0.05 | [jack35_socket](#jack35_socket) |
| `CONNECTORS.jack35.clearance_height` | 0.05 | mm | 0.05 to 0.05 | [jack35_socket](#jack35_socket) |
| `CONNECTORS.c13.density` | 1300 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.c13.clearance` | 0.2 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.c13.mating.extraction.max` | 50 | N |  | [iec60320_withdrawal](#iec60320_withdrawal) |
| `CONNECTORS.c7.density` | 1300 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.c7.clearance` | 0.2 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.cee77.density` | 1200 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.cee77.clearance` | 0.3 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.cee716.density` | 1200 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.cee716.clearance` | 0.3 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.xlr3.density` | 2500 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.xlr3.clearance` | 0.2 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.m12a.density` | 2500 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.m12a.clearance` | 0.15 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.usb_micro.density` | 1400 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.usb_micro.clearance` | 0.05 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.dc5521.density` | 1400 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.dc5521.clearance` | 0.05 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.dc5525.density` | 1400 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.dc5525.clearance` | 0.05 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.dc4017.density` | 1400 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.dc4017.clearance` | 0.05 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.idc10.density` | 1300 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.idc10.clearance` | 0.1 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.servo3.density` | 1300 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.servo3.clearance` | 0.1 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.pin_m.density` | 2500 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.pin_m.clearance` | 0.1 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.pin_f.density` | 1300 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.pin_f.clearance` | 0.1 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.batt35.density` | 2200 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.batt35.clearance` | 0.1 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.bal5.density` | 1300 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.bal5.clearance` | 0.1 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.dsub9.density` | 2200 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.dsub9.clearance` | 0.1 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.dsub15.density` | 2200 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.dsub15.clearance` | 0.1 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.dsub25.density` | 2200 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.dsub25.clearance` | 0.1 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.de15.density` | 2200 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.de15.clearance` | 0.1 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.m8a3.density` | 2500 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.m8a3.clearance` | 0.1 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.m8a4.density` | 2500 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.m8a4.clearance` | 0.1 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.bnc.density` | 4500 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.bnc.clearance` | 0.1 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.dp.density` | 1400 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.dp.clearance` | 0.06 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.dp.mating.insertion.max` | 44.1 | N |  | [dp_mating](#dp_mating) |
| `CONNECTORS.dp.mating.latched_min` | 49 | N |  | [dp_mating](#dp_mating) |
| `CONNECTORS.sata.density` | 1400 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.sata.clearance` | 0.06 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.sata.mating.insertion.max` | 45 | N |  | [sata_mating](#sata_mating) |
| `CONNECTORS.sata.mating.extraction.min` | 10 | N |  | [sata_mating](#sata_mating) |
| `CONNECTORS.fc.density` | 6000 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.fc.clearance` | 0.1 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.lc.density` | 1300 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.lc.clearance` | 0.05 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.sc.density` | 1300 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.sc.clearance` | 0.05 | mm |  | [connector_body](#connector_body) |
| `CONNECTORS.st.density` | 7900 | kg/m³ |  | [connector_body](#connector_body) |
| `CONNECTORS.st.clearance` | 0.1 | mm |  | [connector_body](#connector_body) |
| `fc.SPRING_FORCE.min` | 7.8 | N | 7.8 to 11.8 | [fc_interface](#fc_interface) |
| `fc.SPRING_FORCE.max` | 11.8 | N | 7.8 to 11.8 | [fc_interface](#fc_interface) |
| `fc.PITCH` | 0.75 | mm | 0.75 to 0.75 | [fc_interface](#fc_interface) |
| `fc.MAJOR` | 8 | mm | 8 to 8 | [fc_interface](#fc_interface) |
| `fc.FERRULE_RADIUS` | 2.5 | mm (Ø) | 2.5 to 2.5 | [fc_interface](#fc_interface) |
| `fc.KEY_WIDTH` | 2 | mm | to 2.14 | [fc_interface](#fc_interface) |
| `fc.SPRING_RATE` | 10 | N/mm |  | [fc_spring_rate](#fc_spring_rate) |
| `fc.FERRULE_TRAVEL` | 1.5 | mm |  | [fc_spring_rate](#fc_spring_rate) |
| `lc.SPRING_FORCE.min` | 5 | N | 5 to 6 | [lc_interface](#lc_interface) |
| `lc.SPRING_FORCE.max` | 6 | N | 5 to 6 | [lc_interface](#lc_interface) |
| `lc.FERRULE_RADIUS` | 1.249 | mm (Ø) | 1.248 to 1.25 | [lc_interface](#lc_interface) |
| `lc.SPRING_RATE` | 5 | N/mm |  | [lc_latch](#lc_latch) |
| `lc.FERRULE_TRAVEL` | 2 | mm |  | [lc_latch](#lc_latch) |
| `lc.LATCH_RATE` | 0.02 | N m/rad |  | [lc_latch](#lc_latch) |
| `sc.SPRING_FORCE.min` | 7.8 | N | 7.8 to 11.8 | [sc_interface](#sc_interface) |
| `sc.SPRING_FORCE.max` | 11.8 | N | 7.8 to 11.8 | [sc_interface](#sc_interface) |
| `sc.FERRULE_RADIUS` | 2.5 | mm (Ø) | 2.5 to 2.5 | [sc_interface](#sc_interface) |
| `sc.SPRING_RATE` | 10 | N/mm |  | [sc_latch](#sc_latch) |
| `sc.FERRULE_TRAVEL` | 2 | mm |  | [sc_latch](#sc_latch) |
| `sc.ARM_RATE` | 0.25 | N m/rad |  | [sc_latch](#sc_latch) |
| `st.FERRULE_RADIUS` | 2.5 | mm (Ø) | 2.5 to 2.5 | [st_interface](#st_interface) |
| `st.SPRING_FORCE.min` | 7.8 | N |  | [st_estimate](#st_estimate) |
| `st.SPRING_FORCE.max` | 11.8 | N |  | [st_estimate](#st_estimate) |
| `st.SPRING_RATE` | 10 | N/mm |  | [st_estimate](#st_estimate) |
| `st.TURN` | 90 | degrees |  | [st_estimate](#st_estimate) |
| `dp.WIDTH` | 16.1 | mm | 16.1 to 16.1 | [dp_shell](#dp_shell) |
| `dp.HEIGHT` | 4.76 | mm | 4.76 to 4.76 | [dp_shell](#dp_shell) |
| `dp.LATCHED_MIN` | 49 | N | 49 to 49 | [dp_mating](#dp_mating) |
| `dp.ARM_RATE` | 0.02 | N m/rad |  | [dp_latch](#dp_latch) |
| `dp.CHAMFER` | 1.5 | mm |  | [dp_latch](#dp_latch) |
| `dp.BUTTON_RATE` | 0.3 | N/mm |  | [dp_latch](#dp_latch) |
| `rj45.LATCH_RATE` | 0.03 | N m/rad |  | [rj45_latch](#rj45_latch) |
| `rj45.LATCHED_MIN` | 89 | N | 89 to 89 | [rj45_mating](#rj45_mating) |
| `bnc.TWIST` | 90 | degrees |  | [bnc_bayonet](#bnc_bayonet) |
| `bnc.SLEEVE_FRICTION` | 0.001 | N m |  | [bnc_bayonet](#bnc_bayonet) |
| `sata.PITCH` | 1.27 | mm | 1.27 to 1.27 | [sata_pitch](#sata_pitch) |
| `sata.LATCH_RATE` | 0.01 | N m/rad |  | [sata_latch](#sata_latch) |
| `sata.REST` | 0.12 | rad |  | [sata_latch](#sata_latch) |
| `sata.LATCH_STRENGTH` | 20 | N |  | [sata_latch](#sata_latch) |
| `threads.clearance_range.external.min (M8 × 0.75)` | 0.015 | mm |  | [thread_fit](#thread_fit) |
| `threads.clearance_range.external.max (M8 × 0.75)` | 0.0609546 | mm |  | [thread_fit](#thread_fit) |
| `threads.clearance_range.internal.min (M8 × 0.75)` | 0.015 | mm |  | [thread_fit](#thread_fit) |
| `threads.clearance_range.internal.max (M8 × 0.75)` | 0.065115 | mm |  | [thread_fit](#thread_fit) |

### Connector dimensions

| Family | Standard | Published figures used | Not from a source |
|---|---|---|---|
| `usb_c` | USB Type-C Cable and Connector Specification | receptacle opening 8.34 × 2.56, plug insertion length ≈ 6.65: https://www.accesscomms.com.au/usb-connector-dimensions/; receptacle opening 8.34 +0.06/−0.02 × 2.56 ± 0.04: GCT USB4900 drawing, https://www.mouser.lt/datasheet/3/1507/1/usb4900.pdf | plug inner cavity 6.95 × 1.00 (receptacle tongue); overmold 12 × 6.5 × 18 |
| `usb_a` | USB 2.0 Specification (Standard-A) | plug body length ≈ 12: https://www.accesscomms.com.au/usb-connector-dimensions/; plug shell 12.00 × 4.50, receptacle opening 12.50 × 5.12: Adam Tech USB-A drawings, https://dtsheet.com/doc/1419227/usb-connector; receptacle opening 12.50 ± 0.10 × 5.12 ± 0.10: TE Connectivity 108-1586, https://en.eeworld.com.cn/datasheet/view/3886042.html | inner cavity (receptacle tongue) 11.2 × 1.85, upper half |
| `hdmi_a` | HDMI Specification (Type A) | plug 13.9 × 4.45, receptacle 14 × 4.55: https://en.wikipedia.org/wiki/HDMI | bottom chamfers 1.3; insertion depth 9.5; inner cavity 10.9 × 1.5 |
| `rj45` | IEC 60603-7 (8-way modular) | plug 11.68 wide, 8.00 high with latch, 22.48 long; insertion height 6.60: https://en.wikipedia.org/wiki/Modular_connector | latch 4.2 wide, 15 long, its spring and shoulder (rj45.py); insertion depth 14; boot 13 × 10 × 16; jack: bore, latch recess, back wall (rj45.py) |
| `rj9` | 4-way modular (handset) | plug width 7.7: https://en.wikipedia.org/wiki/Modular_connector | height 6.60 (modular insertion height); latch; insertion depth 10 |
| `jack35` | IEC 60603-11 (3.5 mm) | Ø3.5, length 15: https://en.wikipedia.org/wiki/Phone_connector_(audio); socket bore Ø3.60: Same Sky SJ3-35083D, https://www.digikey.com/en/products/detail/same-sky-formerly-cui-devices/SJ3-35083D-TR/24627981 | overmold Ø6 × 18; insulator rings at 4.0–5.5 and 7.7–9.2 from the tip |
| `c13` | IEC 60320-1 | pin centres 14 mm across, 4 mm vertical offset: https://en.wikipedia.org/wiki/IEC_60320 | face 24.0 × 15.5 with 4.5 chamfers; blade holes 2.4 × 4.6; depth 13 |
| `c7` | IEC 60320-1 | pin centres 8.6 mm, C8 inlet 10 mm deep: https://en.wikipedia.org/wiki/IEC_60320 | lobes Ø9.2; pin holes Ø2.6 |
| `cee77` | CEE 7 | pins 4.8 × 19 mm, 19 mm apart; CEE 7/5 recess 15 mm deep: https://en.wikipedia.org/wiki/CEE_7 | plug face Ø36; socket without earth pin or clips; grip 40 × 38 × 30 |
| `cee716` | CEE 7 | pin length and spacing as CEE 7/6: https://en.wikipedia.org/wiki/CEE_7 | pins Ø4.0, parallel; body 35 × 13.5; recess 6 |
| `xlr3` | IEC 61076-2-103 | no published dimensions found; IEC 61076-2-103 not consulted | insert Ø19 with 2.6 key groove; pin positions; depth 11; male shell Ø23 |
| `m12a` | IEC 61076-2-101 | thread M12 × 1 (IEC 61076-2-101, not consulted) | insert Ø10; key 1.6; pins on Ø5; nut Ø15 / bore Ø12.6 |
| `usb_micro` | USB 2.0 Specification (Micro-B) | receptacle opening 6.85 × 1.8: https://www.accesscomms.com.au/usb-connector-dimensions/ | plug 6.80 × 1.75 with 0.75 chamfers; tongue cavity 5.6 × 0.62; insertion depth 5.6 |
| `dc5521` | IEC 60130-10 | 5.5 × 2.1 mm: IEC 60130-10 Type A, https://en.wikipedia.org/wiki/Coaxial_power_connector | plug length 9.5; overmold and jack body |
| `dc5525` | IEC 60130-10 | 5.5 × 2.5 mm: IEC 60130-10 Type A, https://en.wikipedia.org/wiki/Coaxial_power_connector | plug length 9.5; overmold and jack body |
| `dc4017` | EIAJ RC-5320A | 4 × 1.7 mm: EIAJ-02, https://en.wikipedia.org/wiki/Coaxial_power_connector; barrel length 9.5 (EIAJ-02): https://en.wikipedia.org/wiki/Coaxial_power_connector | overmold and jack body |
| `idc10` | IDC ribbon socket, 0.1 in pitch | 2.54 mm pin pitch (0.1 in) | socket 15.0 × 6.2 with key 4.6; box header 20.3 × 8.85; depth 6 |
| `servo3` | 3-way crimp housing, 0.1 in pitch (hobby servo) | 2.54 mm (0.1 in) pitch, 1 × 3: https://www.pololu.com/product/1902/specs; 0.64 mm square posts: https://mantech.co.za/datasheets/products/XH-JST.pdf | housing 7.6 × 2.6 with a 1.6 × 0.6 rib, 14.5 long; receiver slot 10 × 5; depth 6 |
| `pin_m` | 0.1 in pitch jumper wire | 2.54 mm pitch, 0.64 mm square posts: https://mantech.co.za/datasheets/products/XH-JST.pdf | housing 2.5 × 2.5 × 14; pin 6 long; breadboard block 7.62 square |
| `pin_f` | 0.1 in pitch jumper wire | 2.54 mm pitch, 0.64 mm square posts: https://mantech.co.za/datasheets/products/XH-JST.pdf | housing 2.5 × 2.5 × 14; post 6 above a 2.5 base |
| `batt35` | 2-pole battery connector, 3.5 mm bullets, 7.2 mm pitch | 7.2 mm pitch: https://altronics.cl/uploads/XT-60.pdf; 3.5 mm bullets | front 13.6 × 6.4 with 1.6 chamfers, body 15.8 × 8.2 with 2.0 chamfers; insertion depth 8 |
| `bal5` | 5-way wire-to-board housing, 2.5 mm pitch | header width 2.5 (n − 1) + 4.9, 0.64 mm posts: https://mantech.co.za/datasheets/products/XH-JST.pdf | housing 12.9 × 4.2 with two 1.2 ribs; header depth 6; insertion depth 6 |
| `dsub9` | IEC 60807-3 / MIL-DTL-24308, shell size E | male shell 16.92 × 8.36, flange 30.81 × 12.55: https://www.farnell.com/datasheets/2722993.pdf; 2.77 mm pitch: https://uk.rs-online.com/p/d-sub-connectors/2411334 | female D 16.30 × 7.80 (male shell 16.92 × 8.36 less its wall); row spacing 2.84; hood 31.5 × 15.5 × 32; engagement 6 |
| `dsub15` | IEC 60807-3 / MIL-DTL-24308, shell size A | female D 16.33 / 24.66 / 38.38, male shell 16.92 / 25.25 / 38.96, holes 24.99 / 33.32 / 47.04, flange 30.81 / 39.14 / 53.04 (shells E, A, B): https://dtsheet.com/doc/1419327/d-subminiature; 2.77 mm pitch, 2.84 mm row spacing: https://dtsheet.com/doc/1419302/d-subminiature | hood 40 × 15.5 × 32; contact holes Ø1.2; engagement 6; clearance 0.1 |
| `dsub25` | IEC 60807-3 / MIL-DTL-24308, shell size B | female D 16.33 / 24.66 / 38.38, male shell 16.92 / 25.25 / 38.96, holes 24.99 / 33.32 / 47.04, flange 30.81 / 39.14 / 53.04 (shells E, A, B): https://dtsheet.com/doc/1419327/d-subminiature; 2.77 mm pitch, 2.84 mm row spacing: https://dtsheet.com/doc/1419302/d-subminiature | hood 54 × 15.5 × 32; contact holes Ø1.2; engagement 6; clearance 0.1 |
| `de15` | IEC 60807-3 / MIL-DTL-24308, shell size E, three rows | female D 16.33 / 24.66 / 38.38, male shell 16.92 / 25.25 / 38.96, holes 24.99 / 33.32 / 47.04, flange 30.81 / 39.14 / 53.04 (shells E, A, B): https://dtsheet.com/doc/1419327/d-subminiature; high density: 15 contacts in shell E, 2.29 mm pitch, 1.98 mm row spacing: https://docs.rs-online.com/6a2b/A700000015406202.pdf | shell wall 0.3; pins Ø0.8; hood 31.5 × 15.5 × 30; engagement 6; clearance 0.1 |
| `m8a3` | IEC 61076-2-104 | thread M8 × 1, nut SW9, IEC 61076-2-104: https://docs.rs-online.com/d63c/A700000016092333.pdf | insert Ø5.8; key 1.0; pins on Ø3.5; nut as a ring Ø9 / bore Ø8.2; body Ø10 |
| `m8a4` | IEC 61076-2-104 | thread M8 × 1, nut SW9, IEC 61076-2-104: https://docs.rs-online.com/d63c/A700000016092333.pdf | insert Ø5.8; key 1.0; pins on Ø3.5; nut as a ring Ø9 / bore Ø8.2; body Ø10 |
| `bnc` | IEC 61169-8 | interface (barrel 9.78–9.91, sleeve ≥ 10.52 inside, pin 1.32–1.37, 1/4 turn): https://www.chipfind.net/static/pdf/amphenol/bnc_coaxial_connectors.pdf; coupling nut Ø14.50: https://www.milestek.com/media/descriptions/productspecs/MTCN0001.pdf | studs Ø2.1, 5.5 from the jack's front, out to Ø12.6; slot 2.4 wide, entry 4.95 deep; barrel 9.9 × 11.5; crimp ferrule Ø8.6 × 8, boot Ø7.2 × 14 |
| `dp` | VESA DisplayPort (standard connector) | shell 16.10 × 4.76: https://dtsheet.com/doc/1419298/display-port-and-mini-display-port; two metal latches (left, right) in the plug: https://www.tti.com/content/dam/ttiinc/manufacturers/molex/doc/molex-displayport-interconnect-system-datasheet-specification.pdf | chamfer 1.5 at one bottom corner (the D shape); 8.5 into the receptacle; overmold 20 × 8 × 28; latch arms 1.2 wide at ±5.55, their roots 12 behind the receptacle's face, hooks 0.9 high; their springs; the release button and its spring (dp.py); receptacle: shell walls 0.4, latch holes 1.8 × 2.2, its back (dp.py) |
| `sata` | Serial ATA (signal segment, 1.27 mm pitch) | pitch 1.27 (7 positions): https://docs.rs-online.com/5ea2/A700000013663725.pdf; latch: a spring fixed at the front, shoulders up into depressions under the mating connector's top cover, a release tab pressed down: https://patents.google.com/patent/US7083459 | housing 10 × 4.2, 7 into the device connector; overmold 11 × 5 × 14; tongue 7.8 × 1.0 with an L-shaped key 0.7 × 2.4 at one end; latch spring 6 wide, 9 long, 0.3 thick, its root 1 mm behind the front; two shoulders 1.2 wide, 0.8 high; its spring (sata.py); device connector: walls, top cover with two depressions, back wall (sata.py); latch strength 20 N in the check (no public figure found) |
| `fc` | IEC 61754-13 | thread M8 × 0.75, ferrule Ø2.5, key: https://en.wikipedia.org/wiki/Optical_fiber_connector; ferrule force 7.8 to 11.8 N when mated (IEC 60874-19-1 / 61754-13), key width ≤ 2.14 mm: https://trigopi.com/wp-content/uploads/2024/10/FC_Connector_datasheet.pdf; adapter 15 square, 15 long with a 4 mm flange, nut Ø9.7: fc_adapter_drawing (sources.py) | ferrule spring rate 10 N/mm and travel 1.5 mm (the standard gives the force when mated); ferrule length 10, nose Ø4 × 2 around Ø2.6, key 2.0 × 0.65 on it; shoulder Ø6.4 × 1, body Ø6.4 × 8, boot Ø6.8 to Ø3.8 over 31; nut 7 long, its thread 4 long, its lip bore Ø6.8; adapter bore Ø4.2, keyway 60° wide and 2.5 deep, sleeve bore Ø2.53 from 2.6 deep; adapter flange 15 × 15 × 4, device face 24 × 24 × 16 |
| `lc` | IEC 61754-20 | ferrule Ø1.2485 to 1.2495, ferrule force 5.0 to 6.0 N when mated: lc_interface (sources.py) | housing 4.5 × 4.5 × 16.5, boot Ø4.2 to Ø2.6 over 20; latch: hinge 5.5 from the mating plane on the housing's top, plate 3 × 0.5 × 8 at 0.09 rad, lug 2.4 wide, 0.75 high, 1 to 3 behind the hinge, its front a 1.4 mm ramp, its back leaning back 0.22 mm at its top; torsion spring 0.02 N m/rad; ferrule spring rate 5 N/mm and travel 1.5 mm (the standard gives the force when mated); adapter bore 4.6 wide, 5.6 high, window 3 long, stop 7.2 in, optical plane 9 in; device face 14 × 14 |
| `sc` | IEC 61754-4 | ferrule Ø2.5, ferrule force 7.8 to 11.8 N when mated: sc_interface (sources.py) | inner housing 5.4 square, 20 long, recesses 4.4 wide from 4 to 6 whose catch leans back 25°, front chamfered from 7 to 8; grip 7.4 × 9.0 × 14.5, 1.8 mm of travel, slots 3.8 wide from 3 to 6.5 with two bars 0.6 wide, key 2 × 0.6; latch arms hinged 4.1 from the axis, 12 deep, torsion spring 0.25 N m/rad each; hooks 2.4 wide, catch 0.6, ears beside them; ferrule spring rate 10 N/mm and travel 2 mm (the standard gives the force when mated); adapter bore 10.8 × 9.1, stop 8.6 in, optical plane 10 in; device face 16 × 16 |
| `st` | IEC 61754-2 (BFOC/2.5) | ferrule Ø2.5, bayonet coupling nut, spring-loaded ferrule: st_interface (sources.py) | ferrule force when mated 7.8 to 11.8 N: the FC and SC range, not in the standard's public preview; ferrule spring rate 10 N/mm and travel 2 mm; nose Ø4 × 4 with a key 1.0 × 0.55; body Ø6.2 × 12; boot Ø6 to Ø3.6 over 28; coupling nut Ø9.6, bore Ø6.5, 7.5 long; slots 1.7 wide: entries, a quarter-turn arc, a 0.4 notch; adapter barrel Ø6.2, bore Ø4.2, 8 long, keyway 1.2 wide; studs 1.5 square out to Ø8.4, 3 deep; flange 12 square, 3 thick; device face 18 square |

### Sources

- <a id="h05vvf"></a>**h05vvf** (datasheet): H05VV-F 3G0.75 mm² (EN 50525-2-11), the cord of a C13 power lead: Helukabel 29453, outer Ø 6.0 to 7.6 mm, approx. 60 kg/km; Klaus Faber 030016, outer Ø approx. 6.50 mm, 70 kg/km. <https://shop.helukabel.com/cz-en/h05vv-f-05vv-f-m29450/29453>, <https://shop.faberkabel.de/en/Flexible-wires/Insulated-Cords/H05VV-F/030016.html>
- <a id="h03vvh2f"></a>**h03vvh2f** (datasheet): H03VVH2-F 2 × 0.75 mm², the flat figure-8 cord of a C7 lead: Sonepar sheet 3.2 × 5.2 to 3.8 × 6.3 mm, 37 kg/km; Klaus Faber 031049, 6.4 × 3.9 mm, 39 kg/km; Böhm, 32 kg/km; Letronic, 4.0 / 5.6 mm, 40 kg/km. Filaire's figure-8 is d high and 2 d wide. <https://res.cloudinary.com/sonepar-fr/raw/upload/s--s3hkfwIM--/v1/documents/49/H03VVH2-F.pdf>, <https://shop.faberkabel.de/out/downloads/uploads/EN/dbl_h03vvh2.pdf>, <https://www.icsgroup.ru/boehm-kabel/files/H03VVH2-F.pdf>, <https://letronic.de/en/produkte/datenblatt/679/h03vvh2-f>
- <a id="usb_c_cable"></a>**usb_c_cable** (datasheet): USB-C to USB-C cables: Delock 83867, cable diameter approx. 4.0 mm; Tripp Lite U040-C1M-C-5A, 3.8 mm; Eaton U420-01M-G25ARA, 5.2 mm. <https://www.tme.eu/Document/56902cdf7b045b7ebe7c3a5ed13f06f3/DELOCK-83867_EN.pdf>, <https://www.mouser.com/datasheet/2/411/u040c1mc5a-1717239.pdf>, <https://www.eaton.com/us/en-us/skuPage.U420-01M-G25ARA.html>
- <a id="telegaertner_cat6"></a>**telegaertner_cat6** (datasheet): Telegärtner Cat.6 U/UTP patch cable 4 × 2 × AWG24/7, PVC: outer diameter 5.4 ± 0.2 mm, weight 33 kg/km. <https://www.telegaertner.com/fileadmin/pdms_files/100013078_DST_EN.pdf>
- <a id="hdmi_cable"></a>**hdmi_cable** (datasheet): High Speed HDMI cables, 28 AWG: Delock 82583, cable diameter approx. 7.3 mm; Secomp 11.99.5740, OD 7.3 ± 0.2 mm. <https://www.tme.eu/Document/80c86638e858ac17d0910e7811f372ea/DELOCK-82583_EN.pdf>, <https://www.secomp.de/media/pdf/s11/11995740_en_data_scmp.pdf>
- <a id="mic_cable"></a>**mic_cable** (datasheet): 2 × 0.22 mm² microphone cables: Klotz MY206, Ø 6.0 mm, 0.04 kg/m; Sommer Stage 22 Highflex, Ø 6.40 mm, 47 g/m; Cordial CMK 222, 6.4 ± 0.2 mm, 53 g/m; Sommer Stage 22 Highflex VT, 6.5 mm, 56 g/m. <https://www.bax-shop.fr/downloads/products/9000-0143-3209/my206_e.pdf>, <https://cdn.shopify.com/s/files/1/0460/9785/8718/files/200-0001.pdf>, <https://www.thomann.de/be/cordial_cmk_222_sw.htm>, <https://www.thomann.de/be/sommer_cable_sc_stage_22_highflex_vt.htm>
- <a id="speaker_cable"></a>**speaker_cable** (datasheet): 2 × 1.5 mm² flat speaker cables: Helukabel 40025, 5.5 × 2.6 mm, approx. 37 kg/km; Prysmian (Draka) Speaker 2 × 1.5 mm² flat, 3.0 × 6.5 mm. Filaire's figure-8 is d high and 2 d wide. <https://shop.helukabel.com/at-en/speaker-cable-m40180/40025>, <https://mrcable.ru/upload/iblock/f5a/0lynreubljpvhg1e13rdt12gr7ekv1wz.pdf>
- <a id="murr_m12"></a>**murr_m12** (datasheet): Murrelektronik M12 sensor cables, PUR 4 × 0.34 mm²: outer diameter 4.5 mm ± 5 %, cable weight 27.6, 33 and 36.3 g/m (cable types 3 and 634). <https://www.mouser.lt/datasheet/3/5927/2/7004_12341_6342500_Product_PDF_en.pdf>, <https://www.mouser.lt/datasheet/3/5927/1/7000_40021_0340500_Product_PDF_en.pdf>, <https://static.chipdip.ru/lib/045/DOC045045007.pdf>
- <a id="3m_3365"></a>**3m_3365** (datasheet): 3M 3365/10 round-conductor flat cable: 10 conductors 28 AWG (7/36), pitch 1.27 mm, ribbon thickness 0.89 mm (0.035 in), width 12.70 mm. <https://azcus.digikey.com/en/products/detail/3m/3365-10-100/1107680>
- <a id="liycy"></a>**liycy** (datasheet): Lapp UNITRONIC LiYCY, screened data cable 0.14 mm²: 15 cores Ø 6.9 mm, 86 kg/km; 25 cores Ø 8.4 mm, 149 kg/km (approximate weights). <https://efobasen.efo.no/API/Produktfiler/LastNed?id=652619>
- <a id="vga_cable"></a>**vga_cable** (datasheet): StarTech coax VGA cables HD15 M/M, cable OD 9 mm: 195 g at 1 m, 271 g at 1.8 m, 748 g at 7.6 m; the cable's own weight from the differences, 84 to 95 g/m (the connectors cancel out). <https://media.bechtle.com/asrc/180712/1c4b3d4ee288fc9434f5175bf56070570/c3/-/eda8d15b4d144991843bca49c4ff50f5/startech-vga-kabel-1-m-adatlap-1>, <https://www.mouser.lt/datasheet/3/6177/1/mxt101mmhq_datasheet.pdf>, <https://www.farnell.com/datasheets/4813572.pdf>
- <a id="murr_m8"></a>**murr_m8** (datasheet): Murrelektronik M8 sensor cables, PUR 4 × 0.25 mm²: outer diameter 4.5 mm ± 5 %, cable weight 32.01 and 33 g/m (cable types 2 and 3). <https://docs.rs-online.com/164e/A700000016091853.pdf>, <https://docs.rs-online.com/9bb7/A700000016091289.pdf>, <https://docs.rs-online.com/45f7/A700000011068082.pdf>
- <a id="can_cable"></a>**can_cable** (datasheet): CAN bus cables 2 × 2 × 0.25 mm², PUR: Helukabel 801982, Ø 8.4 ± 0.3 mm, approx. 80 kg/km; Klaus Faber 101632, Ø 8.4 mm, 68 kg/km. <https://assets-cdn.helukabel.com/suppliers/Helukabel/documents/db/HELUKABEL_M801982_EN_GB.pdf>, <https://www.icsgroup.ru/faber/files/dbl_bus_can_pur.pdf>
- <a id="silicone_wire"></a>**silicone_wire** (datasheet): Lapp ÖLFLEX HEAT 180 SiF A, single silicone wire: 14 AWG Ø 3.5 mm, approx. 22 lbs/mft (32.7 kg/km); 12 AWG Ø 4.1 mm, approx. 33 lbs/mft (49.1 kg/km). A battery lead is two of them, of 14 or 12 AWG. <https://advantageelectricsupplystoragepublic.s3-us-west-1.amazonaws.com/PartAttachment/2093214/Datasheet.pdf>
- <a id="rg58"></a>**rg58** (datasheet): RG 58 C/U coaxial cable: Lapp 2170000, outer diameter 4.95 ± 0.12 mm, approx. 36 kg/km, bending radius at least 25 mm when fixed; Huber+Suhner RG_58_C/U, ø 4.95 mm, approx. 37 g/m; RG58 C/U LSF (RS), 4.95 ± 0.2 mm, 40 kg/km. <https://static.rapidonline.com/pdf/67-5860_v1.pdf>, <https://www.mouser.com/datasheet/3/1498/1/H_S_RG_58_CU_EN.PDF>, <https://nonprod.docs.rs-online.com/024f/0900766b80626139.pdf>
- <a id="bend_radius"></a>**bend_radius** (standard table): bending radii of flexible cables, HD 516 S2 (Nexans' extract): 4 × the diameter for a cable moved freely, up to 12 mm; 3 × when fixed, 6 × when wound again and again. <https://nexans.fr/.rest/eservice/dam/v1/file/223982/RADIUS%20CURVES%20%20FOR%20%20FLEXIBLE%20%20RUBBER%20CABLES%20%20table%20HD516.pdf>
- <a id="sensor_bend"></a>**sensor_bend** (datasheet): PUR sensor cable, Ø 4.50 mm: Phoenix Contact 1400909, smallest bending radius 22.5 mm when fixed, 45 mm when moved. <https://www.phoenixcontact.com/en-ch/products/sensor-actuator-cable-sac-3p-b-1400909>
- <a id="fiber_bend"></a>**fiber_bend** (datasheet): simplex fibre patch cords: EFB-Elektronik, Ø 3 mm, smallest bending radius 30 mm at rest; Rosenberger, Ø 2.0 mm, 30 mm in operation. <https://www.efb-elektronik.de/en/detail/cf55a322ad6f46afb9b4c624ccccfdf0>, <https://datasheet.sic-components.com/Fiber_Optic_Cable_Patch_Cords.pdf>
- <a id="friction_table"></a>**friction_table** (handbook): University of Florida, design lab: static friction on dry concrete and dry wood, soft rubber 0.85 and 0.95, soft plastic 0.6 and 0.7, hard plastic 0.3 and 0.4 (after Engineering ToolBox). <https://web.mae.ufl.edu/designlab/Class%20Projects/Background%20Information/Friction%20coefficients.htm>
- <a id="thin_cord"></a>**thin_cord** (estimate): diameter and weight of the thin cords no datasheet was found for (DC barrel, USB micro-B and A-to-C, 3.5 mm audio, coiled handset). Estimate: the weight is that of the cross-section: its copper (8.96 g/cm³, the cores and shield of the cable's kind) plus the rest in PVC or TPE (1.0 to 1.4 g/cm³); a DC cord lies under H03VVH2-F 2 × 0.5 mm² (3.0 × 4.9 mm, 28 kg/km); a USB 2.0 cable's diameter is that of USB-C cables of 3.5 to 4 mm.
- <a id="cable_weights"></a>**cable_weights** (estimate): weight of USB-C and HDMI cables, whose datasheets give the diameter only. Estimate: the weight of whole cables with their plugs bounds it from above: StarTech USB2CC4MBKE, a 4 m USB-C cable of 143 g (≤ 36 g/m), StarTech HDMM3MHS, a 3 m 28 AWG HDMI cable of 227 g (≤ 76 g/m); the lower end is the copper and PVC of the cross-section. <https://manuals.plus/m/dbbe6d8b0576cc227de6880275c7590ad513fa6616d5b2a5825dc9dfaac89c4e>, <https://www.farnell.com/datasheets/4813596.pdf>
- <a id="hookup_wire"></a>**hookup_wire** (estimate): diameter and weight of the hobby leads (servo, jumper, balance) and of a ribbon cable's PVC. Estimate: from the cross-section: 26 AWG cores in a 1.05 mm servo wire, 26 to 28 AWG in a 1.3 mm jumper wire, 22 AWG in a 1.2 mm balance wire, with copper (8.96 g/cm³) and PVC or silicone (1.1 to 1.4 g/cm³); for the ribbon, 22 g/m for its full section against 17.9 g/m (544 g per 30.48 m roll) from a dealer. <https://ibselectronics.in/products/3m/3365-10-100>
- <a id="stiffness"></a>**stiffness** (estimate): the effective Young's modulus of a whole cable (jacket, insulation, stranded copper). Estimate: no datasheet gives a cable's bending stiffness; set by kind (soft leads 10 to 25 MPa, cords 20 to 160 MPa, coax and ribbon 150 to 300 MPa) to the orders of magnitude of the published E·I (docs/physics.md, Checking a preset against a real cable). Not calibrated.
- <a id="poisson"></a>**poisson** (estimate): the Poisson ratio that gives a cable's torsional stiffness from its modulus. Estimate: close to 0.5, as for the rubbery polymers of jackets; the stranded copper inside does not carry torsion as a solid would.
- <a id="pur_friction"></a>**pur_friction** (estimate): friction of a PUR jacket. Estimate: under soft plastic's 0.6: PUR jackets are made low-adhesion for cable tracks (igus CFBUS.PUR). <https://komplekt-a.ru/image/catalog/pdf/cfbus.pur.pdf>
- <a id="restitution"></a>**restitution** (estimate): restitution of a jacket or a connector on the floor. Estimate: cables barely bounce: 0.1 for jackets, 0.15 for TPE, 0.2 for the harder connector bodies.
- <a id="length_tolerance"></a>**length_tolerance** (estimate): spread of a cable's length around its nominal length (relative standard deviation). Estimate: cable datasheets give length tolerances of 0.4 % to 2.5 % (USB-C 4000 ± 15 mm and 500 ± 15 mm, HDMI 7500 ± 80 mm); 0.5 % to 3 % of standard deviation, wider for hand-made hobby leads. <https://cdn.iceshop.nl/objects/mmo_114675195_1694772804_3444_50.pdf>, <https://www.secomp.de/media/pdf/s11/11995740_en_data_scmp.pdf>
- <a id="retail_lengths"></a>**retail_lengths** (estimate): nominal lengths of each kind of cable. Estimate: the lengths cables of the kind are commonly sold in; their weights are a choice, not a statistic.
- <a id="coiled_cord"></a>**coiled_cord** (estimate): coil diameter, pitch and straight leads of a coiled handset cord. Estimate: measured on photographs of handset cords: close-wound, about 8 to 9 mm across, 4 to 8 cm of straight cord at each end.
- <a id="usb_c_mating"></a>**usb_c_mating** (datasheet): USB Type-C receptacle and plug mating forces, per EIA-364-13 at 12.5 mm/min: insertion 5 to 20 N; extraction 8 to 20 N after five cycles, 6 to 20 N after the specified cycles. <https://www.mouser.lt/pdfDocs/susb013.pdf>
- <a id="usb_a_mating"></a>**usb_a_mating** (datasheet): USB 2.0 Type-A receptacle (Lumberg 2410 05): insertion force ≤ 35 N, withdrawal force 10 to 35 N. <https://lumberg.com/en/products/product/2410+05>
- <a id="hdmi_mating"></a>**hdmi_mating** (datasheet): Molex compact HDMI Type-A receptacle 47659: mating force 44.1 N max; unmating force 9.8 to 38.2 N initially, 4.9 to 39.2 N after 10,000 cycles. <https://dev3.molex.com/content/dam/molex/molex-dot-com/en_us/pdf/datasheets/987652-1741.pdf>
- <a id="rj45_latch"></a>**rj45_latch** (estimate): the RJ45 plug's latch: its size, rest angle and spring, and the jack's catch. Estimate: no public drawing gives the latch's sizes or spring; the spring is chosen so that the latch snaps back into the jack's catch and the latched plug holds the datasheet's 89 N (rj45_mating).
- <a id="bnc_bayonet"></a>**bnc_bayonet** (estimate): the BNC plug's bayonet sleeve: a quarter turn, and the joint friction that keeps it where it is turned. Estimate: BNC connectors couple by a bayonet locked in a quarter turn (the IEC 61169-8 family, not consulted here); the friction and damping of the sleeve's joint are chosen, not measured.
- <a id="rj45_mating"></a>**rj45_mating** (datasheet): Amphenol FCI modular jacks: insertion force 22 N max, withdrawal 9.8 N max with the latch unlocked, 89 N min with it locked. <https://www.mouser.in/en/new/amphenol/fcimodjack/>
- <a id="iec60320_withdrawal"></a>**iec60320_withdrawal** (handbook): Interpower on IEC 60320-1: each C13 contact holds a single-pin 1.5 N gauge for 3 s, and the C13 connector releases a three-pin C14 inlet gauge at 50 N. <https://www.interpower.com/ic/designers/QualityTopics/60320-Withdrawal-Force.html>
- <a id="usb_c_receptacle"></a>**usb_c_receptacle** (datasheet): USB Type-C receptacle opening 8.34 +0.06/−0.02 × 2.56 ± 0.04 mm (GCT USB4900); the plug's shell 8.25 × 2.40 mm. One manufacturer's tolerance: the plug's own is not included. <https://www.mouser.lt/datasheet/3/1507/1/usb4900.pdf>
- <a id="usb_a_interface"></a>**usb_a_interface** (datasheet): USB 2.0 Standard-A receptacle opening 12.50 ± 0.10 × 5.12 ± 0.10 mm (TE Connectivity 108-1586), plug shell 12.00 × 4.50 mm (Adam Tech). The receptacle's spring tabs, which take up part of this play on a real port, are not modelled. <https://en.eeworld.com.cn/datasheet/view/3886042.html>, <https://dtsheet.com/doc/1419227/usb-connector>
- <a id="hdmi_interface"></a>**hdmi_interface** (handbook): HDMI Type A plug 13.9 × 4.45 mm, receptacle 14 × 4.55 mm (nominal, no tolerance given). <https://en.wikipedia.org/wiki/HDMI>, <https://uk.rs-online.com/web/content/product-knowledge/computing-networking/display-video-technology/hdmi-connectors-guide>
- <a id="jack35_socket"></a>**jack35_socket** (datasheet): 3.5 mm socket bore Ø3.60 mm (Same Sky SJ3-35083D, Adam Tech ASJ series) for a Ø3.5 mm plug (nominal, no tolerance given). <https://www.digikey.com/en/products/detail/same-sky-formerly-cui-devices/SJ3-35083D-TR/24627981>, <https://zenode.ai/parts/pxm2n5epom>
- <a id="connector_body"></a>**connector_body** (estimate): effective density of a connector (plastic body with metal parts) and its clearance in its receptacle (where no opening is published: around the outline; else inside and at the tip). Estimate: between plastic (1.0 to 1.4 g/cm³) and brass or steel, by the share of metal: 1.2 to 1.4 g/cm³ for moulded plugs, 2.2 to 2.5 for metal-shelled ones, 4.5 for a BNC; clearances of 0.05 to 0.3 mm, tighter for the small precise connectors.
- <a id="lead_in"></a>**lead_in** (estimate): the lead-ins: how wide, and how much deeper than wide, the bevels are on the front edges of a plug and of its receptacle. Estimate: real connectors have them, but few public drawings give their size. At most 0.5 mm wide on each part, less on a thin wall: a plug and its receptacle together take in an error of 0.3 to 1.3 mm, the order of the 1.0 mm a docking connector's datasheet guarantees (JAE DD1). <https://img.pcbx.com/erp/file/part/spec/DD1B030HA1R500-JAE%20Electronics.pdf>
- <a id="strip"></a>**strip** (estimate): length of insulated core and of bare copper at a stripped end. Estimate: 12 mm of core out of the jacket and 6 mm of bare copper, as for a screw terminal.
- <a id="dp_mating"></a>**dp_mating** (datasheet): Molex DisplayPort 47271/47272: insertion force 44.1 N max, withdrawal 9.8 to 39.2 N (without latch), latch strength pull force 49.0 N min. <https://www.tti.com/content/dam/ttiinc/manufacturers/molex/doc/molex-displayport-interconnect-system-datasheet-specification.pdf>
- <a id="dp_shell"></a>**dp_shell** (datasheet): Adam Tech DPC DisplayPort receptacles: opening 16.10 × 4.76 mm. <https://dtsheet.com/doc/1419298/display-port-and-mini-display-port>
- <a id="dp_latch"></a>**dp_latch** (estimate): the DisplayPort latch arms, hooks and release button, their springs, the chamfer and the receptacle's depth. Estimate: the plug has two metal latches, left and right, and a release on its cover (Molex 47271); their sizes are not in the public datasheets.
- <a id="dp_cable"></a>**dp_cable** (datasheet): DisplayPort 1.2 cables, 28 AWG: StarTech DISPL2M, O.D. 7.3 mm; StarTech DP12-CABLE-10FTW, O.D. 7.5 mm, 184 g for 3 m with its connectors. <https://docs.rs-online.com/7ae6/A700000015091652.pdf>, <https://docs.rs-online.com/049a/A700000013471659.pdf>
- <a id="sata_mating"></a>**sata_mating** (datasheet): Molex SATA signal cable assemblies (with and without latch): mating force 45 N max, unmating force 10 N min. <https://issuu.com/molex/docs/mx10_i/2>
- <a id="sata_pitch"></a>**sata_pitch** (datasheet): TE SATA receptacle (cable-to-board, 7 + 15 positions): 1.27 mm centerline (pitch). <https://docs.rs-online.com/5ea2/A700000013663725.pdf>
- <a id="sata_latch"></a>**sata_latch** (estimate): the SATA latch spring: its size, rest angle, spring and shoulders, and the strength the check pulls with. Estimate: the arrangement is that of a latching connector patent: a spring fixed at the housing's front, shoulders pointing up into depressions under the mating connector's top cover, a release tab pressed down; no public figure for the sizes or the latch strength was found, so the check pulls with 20 N, twice the published least unmating force without a latch. <https://patents.google.com/patent/US7083459>
- <a id="sata_cable"></a>**sata_cable** (estimate): width, thickness and weight of a flat SATA twinax data cable. Estimate: 3M 5602: 26 AWG solid wire in differential pairs, up to 1 m; from the cross-section: 4 signal and 3 drain wires about 1.2 mm apart, 1.6 mm thick, copper (8.96 g/cm³) and a foamed dielectric and PVC jacket (0.9 to 1.4 g/cm³). <https://www.mouser.com/new/3m/3m-5602-cable-assemblies>
- <a id="fiber_simplex"></a>**fiber_simplex** (datasheet): simplex fibre patch cord, Ø 3.0 mm: Prysmian UCFIBRE simplex D42, 3.0 ± 0.1 mm, nominal 10 kg/km; Rosenberger simplex cable 3.0 mm, ± 0.2 mm, 9.0 kg/km (informative). <https://www.prysmian.com/sites/www.prysmian.com/files/media/documents/D42_e_0.pdf>, <https://res.cloudinary.com/rdm/epim/DATA_SH_SIMPLEX_CABLES_PATCHCORD.PDF>
- <a id="fc_interface"></a>**fc_interface** (standard table): FC-PC connector interface, IEC 61754-13:2024 (public preview): ferrule compression force 7.8 to 11.8 N when the plug is mated; thread M8 × 0.75 and ferrule Ø 2.5 mm; plug key at most 2.14 mm wide (FC/PC). <https://standards.iteh.ai/catalog/standards/iec/1aa34a6b-a23b-4c3b-9aee-eedeb56c941e/iec-61754-13-2024>, <https://en.wikipedia.org/wiki/FC_connector>
- <a id="thread_fit"></a>**thread_fit** (standard table): ISO 965-1 fit of a metric thread, 6g external in 6H internal, from its public formulas: position g (15 + 11 P) um below the basic profile, grade 6 pitch-diameter band 90 P^0.4 d^0.1 um (external), 1.32 times that (internal); the same computation as Quincaillerie's fits.py. <https://online.flippingbook.com/view/954046886/678/>, <https://roymech.org/Useful_Tables/Screws/Thread_tol.html>
- <a id="fiber_simplex_2mm"></a>**fiber_simplex_2mm** (datasheet): simplex fibre patch cord, Ø 2.0 mm: Rosenberger simplex cable 2.0 mm, ± 0.15 mm, 4.0 kg/km (informative, read as ± 10 %). <https://res.cloudinary.com/rdm/epim/DATA_SH_SIMPLEX_CABLES_PATCHCORD.PDF>
- <a id="lc_interface"></a>**lc_interface** (standard table): LC connector interface, IEC 61754-20:2012 (public preview): ferrule compression force 5.0 to 6.0 N when the plug is mated; ferrule Ø 1.2485 to 1.2495 mm (grade 1). <https://standards.iteh.ai/catalog/standards/iec/8088f36d-124f-4d10-b0a6-a9a3fdabf8fe/iec-61754-20-2012>
- <a id="lc_latch"></a>**lc_latch** (estimate): geometry and torsion spring of an LC plug's latch, rate and travel of its ferrule's spring. Estimate: the interface standard's figure that places the latch was not available: a lug that snaps into the adapter's window, holds a 20 N pull and lets go with the latch pressed (30 mN m); the spring's rate is chosen, its force when mated is the standard's.
- <a id="sc_interface"></a>**sc_interface** (standard table): SC connector interface, IEC 61754-4:2013 (public preview): ferrule compression force 7.8 to 11.8 N when dimension H is 7 ± 0.1 mm, the plug mated; ferrule Ø 2.5 mm. <https://standards.iteh.ai/catalog/standards/iec/4421580a-0732-4edc-a590-a55394007e28/iec-61754-4-2013>
- <a id="sc_latch"></a>**sc_latch** (estimate): the SC plug's housings and grip, the adapter's latch arms and their springs, the ferrule spring's rate and travel. Estimate: no public drawing gives them: two arms whose hooks hold the inner housing against a 20 N pull on the cable and let go when the grip is pulled (15 N); the spring's force when mated is the standard's.
- <a id="st_interface"></a>**st_interface** (standard table): BFOC/2.5 (ST) connector interface, EN IEC 61754-2:2026 (public preview): a single position plug with a 2.5 mm nominal ferrule, a bayonet coupling nut and a ferrule spring loaded along the optical axis. <https://standards.iteh.ai/catalog/standards/clc/f24c13bc-698e-4c96-96a1-48b9311b8cd6/en-iec-61754-2-2026>
- <a id="st_estimate"></a>**st_estimate** (estimate): the ST plug's ferrule force when mated, its spring, its nut and slots, the adapter's barrel and studs. Estimate: the public preview gives no figures; the force is the range the standards give the other Ø2.5 ferrule families (FC, SC: 7.8 to 11.8 N), the geometry a nut that couples in a quarter turn and holds in its notches.
- <a id="fc_spring_rate"></a>**fc_spring_rate** (estimate): rate and travel of an FC ferrule's spring. Estimate: no public source gives them: the standard fixes the force when mated (7.8 to 11.8 N). 10 N/mm and 1.5 mm keep the mated force inside the travel; what a robot feels is the mated force, drawn in the standard's range.

### Numbers that are not physical values

- `PRESETS.*.lengths weights, layouts, ends, colors`: how often each nominal length, layout, end and colour is drawn: a choice, declared in docs/variation.md.
- `generator.DEFAULT_LENGTH`: the length generated when none is asked for (1 m): a choice.
- `centerline.LOOPS, MIN_LOOPS, HAND, MIN_BEND`: how a coil is drawn (three loops when the cable is long enough, one and a half at least, the smallest 6 cm across): a choice.
- `cable.DAMPING_TIME`: the joints' damping as a time constant: a simulation setting (docs/physics.md).
- `physx.CONTACT_OFFSET, REST_OFFSET, POSITION_ITERATIONS, VELOCITY_ITERATIONS, MAX_DEPENETRATION_VELOCITY`: solver settings of the PhysX layer.
- `articulation.STEP, PERIOD`: the armature the engine layers give each joint, sized as the MuJoCo model's (sim/mujoco_model.py) for a physics step of 1/120 s: an engine setting.
- `newton.ARMATURE_DT, ARMATURE_PERIOD`: the armature the Newton layer adds to each segment's inertia, sized as the MuJoCo model's (sim/mujoco_model.py): an engine setting.
- `newton.FLAT_PERIOD`: how far the stiff axis of a flat cable may turn per step in Newton, which takes one armature for all the axes of a joint: an engine setting.
- `newton.LIMIT`: the rotation limit the Newton layer adds between segments (±170°), wide enough never to be reached: an engine setting, not a property of the cable.
- `JACKETS.*.roughness, connectors colours, SHELL_WALL`: render appearance, not a physical property.
- `bnc.SLEEVE_DAMPING, the latches' and buttons' joint damping`: numerical damping that settles a moving part, not a property of the connector.
- `connectors.TWIST_STEP`: how finely a bayonet's turn is sampled to cut its receptacle.
- `declared.CLIP`: the length's normal draw is kept within ±2.5 standard deviations: a choice.
<!-- sources: end -->
