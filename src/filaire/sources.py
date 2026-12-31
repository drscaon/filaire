"""Where every physical value of Filaire comes from (PRV-33).

Each value that describes the real world (a cable's diameter and weight, a stiffness, a friction, a
connector's dimensions) names its source: a manufacturer's datasheet of a cable of that kind, an
engineering table, or, where none was found, an estimate with what it rests on. Where the source gives
a range, the value and what the generator draws around it must lie within it; tests/test_sources.py
checks both, and that no value is left without a source.

A preset is a kind of cable, not a product: its source is the datasheet of one or two common cables of
that kind (an H05VV-F 3G0.75 mm² cord for the C13 power cord, an RG-58 C/U for the BNC lead). Where a
datasheet gives a single, approximate weight, the range it allows is read as that weight ± 10 %
(APPROXIMATE).

The connector families keep their dimensions in connectors.py, each with the published figures it uses
(`sources`) and what is not from a source (`approximate`); the second table of docs/sources.md lists them.

    python -m filaire.sources     # the tables of docs/sources.md
"""

from __future__ import annotations

from dataclasses import dataclass

from . import bnc, cable, dp, fc, lc, leadin, rj45, sata, sc, st, threads
from .catalog import CONNECTOR_FRICTION, CONNECTOR_RESTITUTION, JACKETS, POISSON, PRESETS
from .connectors import CONNECTORS

KINDS = ("standard table", "datasheet", "handbook", "estimate")
APPROXIMATE = 0.10  # a datasheet's "approx." weight, read as this relative range


@dataclass(frozen=True)
class Source:
    kind: str  # one of KINDS
    title: str
    urls: tuple = ()
    note: str = ""  # for an estimate: what it rests on


SOURCES = {
    "h05vvf": Source(
        "datasheet",
        "H05VV-F 3G0.75 mm² (EN 50525-2-11), the cord of a C13 power lead: Helukabel 29453, outer Ø 6.0 to "
        "7.6 mm, approx. 60 kg/km; Klaus Faber 030016, outer Ø approx. 6.50 mm, 70 kg/km",
        (
            "https://shop.helukabel.com/cz-en/h05vv-f-05vv-f-m29450/29453",
            "https://shop.faberkabel.de/en/Flexible-wires/Insulated-Cords/H05VV-F/030016.html",
        ),
    ),
    "h03vvh2f": Source(
        "datasheet",
        "H03VVH2-F 2 × 0.75 mm², the flat figure-8 cord of a C7 lead: Sonepar sheet 3.2 × 5.2 to 3.8 × 6.3 "
        "mm, "
        "37 kg/km; Klaus Faber 031049, 6.4 × 3.9 mm, 39 kg/km; Böhm, 32 kg/km; Letronic, 4.0 / 5.6 mm, "
        "40 kg/km. Filaire's figure-8 is d high and 2 d wide",
        (
            "https://res.cloudinary.com/sonepar-fr/raw/upload/s--s3hkfwIM--/v1/documents/49/H03VVH2-F.pdf",
            "https://shop.faberkabel.de/out/downloads/uploads/EN/dbl_h03vvh2.pdf",
            "https://www.icsgroup.ru/boehm-kabel/files/H03VVH2-F.pdf",
            "https://letronic.de/en/produkte/datenblatt/679/h03vvh2-f",
        ),
    ),
    "usb_c_cable": Source(
        "datasheet",
        "USB-C to USB-C cables: Delock 83867, cable diameter approx. 4.0 mm; Tripp Lite U040-C1M-C-5A, 3.8 "
        "mm; "
        "Eaton U420-01M-G25ARA, 5.2 mm",
        (
            "https://www.tme.eu/Document/56902cdf7b045b7ebe7c3a5ed13f06f3/DELOCK-83867_EN.pdf",
            "https://www.mouser.com/datasheet/2/411/u040c1mc5a-1717239.pdf",
            "https://www.eaton.com/us/en-us/skuPage.U420-01M-G25ARA.html",
        ),
    ),
    "telegaertner_cat6": Source(
        "datasheet",
        "Telegärtner Cat.6 U/UTP patch cable 4 × 2 × AWG24/7, PVC: outer diameter 5.4 ± 0.2 mm, weight 33 "
        "kg/km",
        ("https://www.telegaertner.com/fileadmin/pdms_files/100013078_DST_EN.pdf",),
    ),
    "hdmi_cable": Source(
        "datasheet",
        "High Speed HDMI cables, 28 AWG: Delock 82583, cable diameter approx. 7.3 mm; Secomp 11.99.5740, "
        "OD 7.3 ± 0.2 mm",
        (
            "https://www.tme.eu/Document/80c86638e858ac17d0910e7811f372ea/DELOCK-82583_EN.pdf",
            "https://www.secomp.de/media/pdf/s11/11995740_en_data_scmp.pdf",
        ),
    ),
    "mic_cable": Source(
        "datasheet",
        "2 × 0.22 mm² microphone cables: Klotz MY206, Ø 6.0 mm, 0.04 kg/m; Sommer Stage 22 Highflex, Ø 6.40 "
        "mm, "
        "47 g/m; Cordial CMK 222, 6.4 ± 0.2 mm, 53 g/m; Sommer Stage 22 Highflex VT, 6.5 mm, 56 g/m",
        (
            "https://www.bax-shop.fr/downloads/products/9000-0143-3209/my206_e.pdf",
            "https://cdn.shopify.com/s/files/1/0460/9785/8718/files/200-0001.pdf",
            "https://www.thomann.de/be/cordial_cmk_222_sw.htm",
            "https://www.thomann.de/be/sommer_cable_sc_stage_22_highflex_vt.htm",
        ),
    ),
    "speaker_cable": Source(
        "datasheet",
        "2 × 1.5 mm² flat speaker cables: Helukabel 40025, 5.5 × 2.6 mm, approx. 37 kg/km; Prysmian (Draka) "
        "Speaker 2 × 1.5 mm² flat, 3.0 × 6.5 mm. Filaire's figure-8 is d high and 2 d wide",
        (
            "https://shop.helukabel.com/at-en/speaker-cable-m40180/40025",
            "https://mrcable.ru/upload/iblock/f5a/0lynreubljpvhg1e13rdt12gr7ekv1wz.pdf",
        ),
    ),
    "murr_m12": Source(
        "datasheet",
        "Murrelektronik M12 sensor cables, PUR 4 × 0.34 mm²: outer diameter 4.5 mm ± 5 %, cable weight "
        "27.6, 33 "
        "and 36.3 g/m (cable types 3 and 634)",
        (
            "https://www.mouser.lt/datasheet/3/5927/2/7004_12341_6342500_Product_PDF_en.pdf",
            "https://www.mouser.lt/datasheet/3/5927/1/7000_40021_0340500_Product_PDF_en.pdf",
            "https://static.chipdip.ru/lib/045/DOC045045007.pdf",
        ),
    ),
    "3m_3365": Source(
        "datasheet",
        "3M 3365/10 round-conductor flat cable: 10 conductors 28 AWG (7/36), pitch 1.27 mm, ribbon thickness "
        "0.89 mm (0.035 in), width 12.70 mm",
        ("https://azcus.digikey.com/en/products/detail/3m/3365-10-100/1107680",),
    ),
    "liycy": Source(
        "datasheet",
        "Lapp UNITRONIC LiYCY, screened data cable 0.14 mm²: 15 cores Ø 6.9 mm, 86 kg/km; 25 cores Ø 8.4 mm, "
        "149 kg/km (approximate weights)",
        ("https://efobasen.efo.no/API/Produktfiler/LastNed?id=652619",),
    ),
    "vga_cable": Source(
        "datasheet",
        "StarTech coax VGA cables HD15 M/M, cable OD 9 mm: 195 g at 1 m, 271 g at 1.8 m, 748 g at 7.6 m; the "
        "cable's own weight from the differences, 84 to 95 g/m (the connectors cancel out)",
        (
            "https://media.bechtle.com/asrc/180712/1c4b3d4ee288fc9434f5175bf56070570/c3/-/eda8d15b4d144991843bca49c4ff50f5/startech-vga-kabel-1-m-adatlap-1",
            "https://www.mouser.lt/datasheet/3/6177/1/mxt101mmhq_datasheet.pdf",
            "https://www.farnell.com/datasheets/4813572.pdf",
        ),
    ),
    "murr_m8": Source(
        "datasheet",
        "Murrelektronik M8 sensor cables, PUR 4 × 0.25 mm²: outer diameter 4.5 mm ± 5 %, cable weight "
        "32.01 and 33 g/m (cable types 2 and 3)",
        (
            "https://docs.rs-online.com/164e/A700000016091853.pdf",
            "https://docs.rs-online.com/9bb7/A700000016091289.pdf",
            "https://docs.rs-online.com/45f7/A700000011068082.pdf",
        ),
    ),
    "can_cable": Source(
        "datasheet",
        "CAN bus cables 2 × 2 × 0.25 mm², PUR: Helukabel 801982, Ø 8.4 ± 0.3 mm, approx. 80 kg/km; Klaus "
        "Faber "
        "101632, Ø 8.4 mm, 68 kg/km",
        (
            "https://assets-cdn.helukabel.com/suppliers/Helukabel/documents/db/HELUKABEL_M801982_EN_GB.pdf",
            "https://www.icsgroup.ru/faber/files/dbl_bus_can_pur.pdf",
        ),
    ),
    "silicone_wire": Source(
        "datasheet",
        "Lapp ÖLFLEX HEAT 180 SiF A, single silicone wire: 14 AWG Ø 3.5 mm, approx. 22 lbs/mft (32.7 kg/km); "
        "12 AWG Ø 4.1 mm, approx. 33 lbs/mft (49.1 kg/km). A battery lead is two of them, of 14 or 12 AWG",
        (
            "https://advantageelectricsupplystoragepublic.s3-us-west-1.amazonaws.com/PartAttachment/2093214/"
            "Datasheet.pdf",
        ),
    ),
    "rg58": Source(
        "datasheet",
        "RG 58 C/U coaxial cable: Lapp 2170000, outer diameter 4.95 ± 0.12 mm, approx. 36 kg/km, bending "
        "radius at least 25 mm when fixed; "
        "Huber+Suhner "
        "RG_58_C/U, ø 4.95 mm, approx. 37 g/m; RG58 C/U LSF (RS), 4.95 ± 0.2 mm, 40 kg/km",
        (
            "https://static.rapidonline.com/pdf/67-5860_v1.pdf",
            "https://www.mouser.com/datasheet/3/1498/1/H_S_RG_58_CU_EN.PDF",
            "https://nonprod.docs.rs-online.com/024f/0900766b80626139.pdf",
        ),
    ),
    "bend_radius": Source(
        "standard table",
        "bending radii of flexible cables, HD 516 S2 (Nexans' extract): 4 × the diameter for a cable moved "
        "freely, up to 12 mm; 3 × when fixed, 6 × when wound again and again",
        (
            "https://nexans.fr/.rest/eservice/dam/v1/file/223982/RADIUS%20CURVES%20%20FOR%20%20FLEXIBLE%20%20"
            "RUBBER%20CABLES%20%20table%20HD516.pdf",
        ),
    ),
    "sensor_bend": Source(
        "datasheet",
        "PUR sensor cable, Ø 4.50 mm: Phoenix Contact 1400909, smallest bending radius 22.5 mm when fixed, "
        "45 mm when moved",
        ("https://www.phoenixcontact.com/en-ch/products/sensor-actuator-cable-sac-3p-b-1400909",),
    ),
    "fiber_bend": Source(
        "datasheet",
        "simplex fibre patch cords: EFB-Elektronik, Ø 3 mm, smallest bending radius 30 mm at rest; "
        "Rosenberger, Ø 2.0 mm, 30 mm in operation",
        (
            "https://www.efb-elektronik.de/en/detail/cf55a322ad6f46afb9b4c624ccccfdf0",
            "https://datasheet.sic-components.com/Fiber_Optic_Cable_Patch_Cords.pdf",
        ),
    ),
    "friction_table": Source(
        "handbook",
        "University of Florida, design lab: static friction on dry concrete and dry wood, soft rubber 0.85 "
        "and "
        "0.95, soft plastic 0.6 and 0.7, hard plastic 0.3 and 0.4 (after Engineering ToolBox)",
        (
            "https://web.mae.ufl.edu/designlab/Class%20Projects/Background%20Information/Friction%20coefficients.htm",
        ),
    ),
    # ------------------------------------------------------------------ estimates
    "thin_cord": Source(
        "estimate",
        "diameter and weight of the thin cords no datasheet was found for (DC barrel, USB micro-B and "
        "A-to-C, "
        "3.5 mm audio, coiled handset)",
        note="the weight is that of the cross-section: its copper (8.96 g/cm³, the cores and shield of the "
        "cable's kind) plus the rest in PVC or TPE (1.0 to 1.4 g/cm³); a DC cord lies under H03VVH2-F 2 × "
        "0.5 mm² "
        "(3.0 × 4.9 mm, 28 kg/km); a USB 2.0 cable's diameter is that of USB-C cables of 3.5 to 4 mm",
    ),
    "cable_weights": Source(
        "estimate",
        "weight of USB-C and HDMI cables, whose datasheets give the diameter only",
        (
            "https://manuals.plus/m/dbbe6d8b0576cc227de6880275c7590ad513fa6616d5b2a5825dc9dfaac89c4e",
            "https://www.farnell.com/datasheets/4813596.pdf",
        ),
        note="the weight of whole cables with their plugs bounds it from above: StarTech USB2CC4MBKE, a 4 m "
        "USB-C cable of 143 g (≤ 36 g/m), StarTech HDMM3MHS, a 3 m 28 AWG HDMI cable of 227 g (≤ 76 g/m); "
        "the lower end is the copper and PVC of the cross-section",
    ),
    "hookup_wire": Source(
        "estimate",
        "diameter and weight of the hobby leads (servo, jumper, balance) and of a ribbon cable's PVC",
        ("https://ibselectronics.in/products/3m/3365-10-100",),
        note="from the cross-section: 26 AWG cores in a 1.05 mm servo wire, 26 to 28 AWG in a 1.3 mm jumper "
        "wire, 22 AWG in a 1.2 mm balance wire, with copper (8.96 g/cm³) and PVC or silicone (1.1 to 1.4 "
        "g/cm³); "
        "for the ribbon, 22 g/m for its full section against 17.9 g/m (544 g per 30.48 m roll) from a dealer",
    ),
    "stiffness": Source(
        "estimate",
        "the effective Young's modulus of a whole cable (jacket, insulation, stranded copper)",
        note="no datasheet gives a cable's bending stiffness; set by kind (soft leads 10 to 25 MPa, cords "
        "20 to "
        "160 MPa, coax and ribbon 150 to 300 MPa) to the orders of magnitude of the published E·I "
        "(docs/physics.md, Checking a preset against a real cable). Not calibrated",
    ),
    "poisson": Source(
        "estimate",
        "the Poisson ratio that gives a cable's torsional stiffness from its modulus",
        note="close to 0.5, as for the rubbery polymers of jackets; the stranded copper inside does not "
        "carry "
        "torsion as a solid would",
    ),
    "pur_friction": Source(
        "estimate",
        "friction of a PUR jacket",
        ("https://komplekt-a.ru/image/catalog/pdf/cfbus.pur.pdf",),
        note="under soft plastic's 0.6: PUR jackets are made low-adhesion for cable tracks (igus CFBUS.PUR)",
    ),
    "restitution": Source(
        "estimate",
        "restitution of a jacket or a connector on the floor",
        note="cables barely bounce: 0.1 for jackets, 0.15 for TPE, 0.2 for the harder connector bodies",
    ),
    "length_tolerance": Source(
        "estimate",
        "spread of a cable's length around its nominal length (relative standard deviation)",
        (
            "https://cdn.iceshop.nl/objects/mmo_114675195_1694772804_3444_50.pdf",
            "https://www.secomp.de/media/pdf/s11/11995740_en_data_scmp.pdf",
        ),
        note="cable datasheets give length tolerances of 0.4 % to 2.5 % (USB-C 4000 ± 15 mm and 500 ± 15 mm, "
        "HDMI 7500 ± 80 mm); 0.5 % to 3 % of standard deviation, wider for hand-made hobby leads",
    ),
    "retail_lengths": Source(
        "estimate",
        "nominal lengths of each kind of cable",
        note="the lengths cables of the kind are commonly sold in; their weights are a choice, not a "
        "statistic",
    ),
    "coiled_cord": Source(
        "estimate",
        "coil diameter, pitch and straight leads of a coiled handset cord",
        note="measured on photographs of handset cords: close-wound, about 8 to 9 mm across, 4 to 8 cm of "
        "straight cord at each end",
    ),
    "usb_c_mating": Source(
        "datasheet",
        "USB Type-C receptacle and plug mating forces, per EIA-364-13 at 12.5 mm/min: insertion 5 to 20 N; "
        "extraction 8 to 20 N after five cycles, 6 to 20 N after the specified cycles",
        ("https://www.mouser.lt/pdfDocs/susb013.pdf",),
    ),
    "usb_a_mating": Source(
        "datasheet",
        "USB 2.0 Type-A receptacle (Lumberg 2410 05): insertion force ≤ 35 N, withdrawal force 10 to 35 N",
        ("https://lumberg.com/en/products/product/2410+05",),
    ),
    "hdmi_mating": Source(
        "datasheet",
        "Molex compact HDMI Type-A receptacle 47659: mating force 44.1 N max; unmating force 9.8 to 38.2 N "
        "initially, 4.9 to 39.2 N after 10,000 cycles",
        ("https://dev3.molex.com/content/dam/molex/molex-dot-com/en_us/pdf/datasheets/987652-1741.pdf",),
    ),
    "rj45_latch": Source(
        "estimate",
        "the RJ45 plug's latch: its size, rest angle and spring, and the jack's catch",
        note="no public drawing gives the latch's sizes or spring; the spring is chosen so that the latch "
        "snaps back into the jack's catch and the latched plug holds the datasheet's 89 N (rj45_mating)",
    ),
    "bnc_bayonet": Source(
        "estimate",
        "the BNC plug's bayonet sleeve: a quarter turn, and the joint friction that keeps it where it is "
        "turned",
        note="BNC connectors couple by a bayonet locked in a quarter turn (the IEC 61169-8 family, not "
        "consulted here); the friction and damping of the sleeve's joint are chosen, not measured",
    ),
    "rj45_mating": Source(
        "datasheet",
        "Amphenol FCI modular jacks: insertion force 22 N max, withdrawal 9.8 N max with the latch unlocked, "
        "89 N min with it locked",
        ("https://www.mouser.in/en/new/amphenol/fcimodjack/",),
    ),
    "iec60320_withdrawal": Source(
        "handbook",
        "Interpower on IEC 60320-1: each C13 contact holds a single-pin 1.5 N gauge for 3 s, and the C13 "
        "connector releases a three-pin C14 inlet gauge at 50 N",
        ("https://www.interpower.com/ic/designers/QualityTopics/60320-Withdrawal-Force.html",),
    ),
    "usb_c_receptacle": Source(
        "datasheet",
        "USB Type-C receptacle opening 8.34 +0.06/−0.02 × 2.56 ± 0.04 mm (GCT USB4900); the plug's shell "
        "8.25 × 2.40 mm. One manufacturer's tolerance: the plug's own is not included",
        ("https://www.mouser.lt/datasheet/3/1507/1/usb4900.pdf",),
    ),
    "usb_a_interface": Source(
        "datasheet",
        "USB 2.0 Standard-A receptacle opening 12.50 ± 0.10 × 5.12 ± 0.10 mm (TE Connectivity 108-1586), "
        "plug shell 12.00 × 4.50 mm (Adam Tech). The receptacle's spring tabs, which take up part of this "
        "play on a real port, are not modelled",
        (
            "https://en.eeworld.com.cn/datasheet/view/3886042.html",
            "https://dtsheet.com/doc/1419227/usb-connector",
        ),
    ),
    "hdmi_interface": Source(
        "handbook",
        "HDMI Type A plug 13.9 × 4.45 mm, receptacle 14 × 4.55 mm (nominal, no tolerance given)",
        (
            "https://en.wikipedia.org/wiki/HDMI",
            "https://uk.rs-online.com/web/content/product-knowledge/computing-networking/display-video-technology/hdmi-connectors-guide",  # noqa: E501
        ),
    ),
    "jack35_socket": Source(
        "datasheet",
        "3.5 mm socket bore Ø3.60 mm (Same Sky SJ3-35083D, Adam Tech ASJ series) for a Ø3.5 mm plug "
        "(nominal, no tolerance given)",
        (
            "https://www.digikey.com/en/products/detail/same-sky-formerly-cui-devices/SJ3-35083D-TR/24627981",
            "https://zenode.ai/parts/pxm2n5epom",
        ),
    ),
    "connector_body": Source(
        "estimate",
        "effective density of a connector (plastic body with metal parts) and its clearance in its "
        "receptacle (where no opening is published: around the outline; else inside and at the tip)",
        note="between plastic (1.0 to 1.4 g/cm³) and brass or steel, by the share of metal: 1.2 to 1.4 "
        "g/cm³ for "
        "moulded plugs, 2.2 to 2.5 for metal-shelled ones, 4.5 for a BNC; clearances of 0.05 to 0.3 mm, "
        "tighter for the small precise connectors",
    ),
    "lead_in": Source(
        "estimate",
        "the lead-ins: how wide, and how much deeper than wide, the bevels are on the front edges of a "
        "plug and of its receptacle",
        ("https://img.pcbx.com/erp/file/part/spec/DD1B030HA1R500-JAE%20Electronics.pdf",),
        note="real connectors have them, but few public drawings give their size. At most 0.5 mm wide on "
        "each part, less on a thin wall: a plug and its receptacle together take in an error of 0.3 to "
        "1.3 mm, the order of the 1.0 mm a docking connector's datasheet guarantees (JAE DD1)",
    ),
    "strip": Source(
        "estimate",
        "length of insulated core and of bare copper at a stripped end",
        note="12 mm of core out of the jacket and 6 mm of bare copper, as for a screw terminal",
    ),
    "dp_mating": Source(
        "datasheet",
        "Molex DisplayPort 47271/47272: insertion force 44.1 N max, withdrawal 9.8 to 39.2 N "
        "(without latch), latch strength pull force 49.0 N min",
        (
            "https://www.tti.com/content/dam/ttiinc/manufacturers/molex/doc/molex-displayport-interconnect-"
            "system-datasheet-specification.pdf",
        ),
    ),
    "dp_shell": Source(
        "datasheet",
        "Adam Tech DPC DisplayPort receptacles: opening 16.10 × 4.76 mm",
        ("https://dtsheet.com/doc/1419298/display-port-and-mini-display-port",),
    ),
    "dp_latch": Source(
        "estimate",
        "the DisplayPort latch arms, hooks and release button, their springs, the chamfer and "
        "the receptacle's depth",
        note="the plug has two metal latches, left and right, and a release on its cover (Molex 47271); "
        "their sizes are not in the public datasheets",
    ),
    "dp_cable": Source(
        "datasheet",
        "DisplayPort 1.2 cables, 28 AWG: StarTech DISPL2M, O.D. 7.3 mm; StarTech DP12-CABLE-10FTW, O.D. "
        "7.5 mm, 184 g for 3 m with its connectors",
        (
            "https://docs.rs-online.com/7ae6/A700000015091652.pdf",
            "https://docs.rs-online.com/049a/A700000013471659.pdf",
        ),
    ),
    "sata_mating": Source(
        "datasheet",
        "Molex SATA signal cable assemblies (with and without latch): mating force 45 N max, unmating force "
        "10 N min",
        ("https://issuu.com/molex/docs/mx10_i/2",),
    ),
    "sata_pitch": Source(
        "datasheet",
        "TE SATA receptacle (cable-to-board, 7 + 15 positions): 1.27 mm centerline (pitch)",
        ("https://docs.rs-online.com/5ea2/A700000013663725.pdf",),
    ),
    "sata_latch": Source(
        "estimate",
        "the SATA latch spring: its size, rest angle, spring and shoulders, and the strength the check pulls "
        "with",
        ("https://patents.google.com/patent/US7083459",),
        note="the arrangement is that of a latching connector patent: a spring fixed at the housing's front, "
        "shoulders pointing up into depressions under the mating connector's top cover, a release tab "
        "pressed down; no public figure for the sizes or the latch strength was found, so the check pulls "
        "with 20 N, twice the published least unmating force without a latch",
    ),
    "sata_cable": Source(
        "estimate",
        "width, thickness and weight of a flat SATA twinax data cable",
        ("https://www.mouser.com/new/3m/3m-5602-cable-assemblies",),
        note="3M 5602: 26 AWG solid wire in differential pairs, up to 1 m; from the cross-section: 4 signal "
        "and 3 drain wires about 1.2 mm apart, 1.6 mm thick, copper (8.96 g/cm³) and a foamed dielectric "
        "and PVC jacket (0.9 to 1.4 g/cm³)",
    ),
    "fiber_simplex": Source(
        "datasheet",
        "simplex fibre patch cord, Ø 3.0 mm: Prysmian UCFIBRE simplex D42, 3.0 ± 0.1 mm, nominal 10 kg/km; "
        "Rosenberger simplex cable 3.0 mm, ± 0.2 mm, 9.0 kg/km (informative)",
        (
            "https://www.prysmian.com/sites/www.prysmian.com/files/media/documents/D42_e_0.pdf",
            "https://res.cloudinary.com/rdm/epim/DATA_SH_SIMPLEX_CABLES_PATCHCORD.PDF",
        ),
    ),
    "fc_interface": Source(
        "standard table",
        "FC-PC connector interface, IEC 61754-13:2024 (public preview): ferrule compression force 7.8 to "
        "11.8 N when the plug is mated; thread M8 × 0.75 and ferrule Ø 2.5 mm; plug key at most 2.14 mm "
        "wide (FC/PC)",
        (
            "https://standards.iteh.ai/catalog/standards/iec/1aa34a6b-a23b-4c3b-9aee-eedeb56c941e/iec-61754-13-2024",
            "https://en.wikipedia.org/wiki/FC_connector",
        ),
    ),
    "thread_fit": Source(
        "standard table",
        "ISO 965-1 fit of a metric thread, 6g external in 6H internal, from its public formulas: position g "
        "(15 + 11 P) um below the basic profile, grade 6 pitch-diameter band 90 P^0.4 d^0.1 um (external), "
        "1.32 times that (internal); the same computation as Quincaillerie's fits.py",
        (
            "https://online.flippingbook.com/view/954046886/678/",
            "https://roymech.org/Useful_Tables/Screws/Thread_tol.html",
        ),
    ),
    "fiber_simplex_2mm": Source(
        "datasheet",
        "simplex fibre patch cord, Ø 2.0 mm: Rosenberger simplex cable 2.0 mm, ± 0.15 mm, 4.0 kg/km "
        "(informative, read as ± 10 %)",
        ("https://res.cloudinary.com/rdm/epim/DATA_SH_SIMPLEX_CABLES_PATCHCORD.PDF",),
    ),
    "lc_interface": Source(
        "standard table",
        "LC connector interface, IEC 61754-20:2012 (public preview): ferrule compression force 5.0 to 6.0 N "
        "when the plug is mated; ferrule Ø 1.2485 to 1.2495 mm (grade 1)",
        (
            "https://standards.iteh.ai/catalog/standards/iec/8088f36d-124f-4d10-b0a6-a9a3fdabf8fe/iec-61754-20-2012",
        ),
    ),
    "lc_latch": Source(
        "estimate",
        "geometry and torsion spring of an LC plug's latch, rate and travel of its ferrule's spring",
        note="the interface standard's figure that places the latch was not available: a lug that snaps into "
        "the adapter's window, holds a 20 N pull and lets go with the latch pressed (30 mN m); the spring's "
        "rate is chosen, its force when mated is the standard's",
    ),
    "sc_interface": Source(
        "standard table",
        "SC connector interface, IEC 61754-4:2013 (public preview): ferrule compression force 7.8 to 11.8 N "
        "when dimension H is 7 ± 0.1 mm, the plug mated; ferrule Ø 2.5 mm",
        (
            "https://standards.iteh.ai/catalog/standards/iec/4421580a-0732-4edc-a590-a55394007e28/iec-61754-4-2013",
        ),
    ),
    "sc_latch": Source(
        "estimate",
        "the SC plug's housings and grip, the adapter's latch arms and their springs, the ferrule spring's "
        "rate and travel",
        note="no public drawing gives them: two arms whose hooks hold the inner housing against a 20 N pull "
        "on the cable and let go when the grip is pulled (15 N); the spring's force when mated is the "
        "standard's",
    ),
    "st_interface": Source(
        "standard table",
        "BFOC/2.5 (ST) connector interface, EN IEC 61754-2:2026 (public preview): "
        "a single position plug with a 2.5 mm nominal ferrule, a bayonet coupling nut "
        "and a ferrule spring loaded along the optical axis",
        (
            "https://standards.iteh.ai/catalog/standards/clc/f24c13bc-698e-4c96-96a1-48b9311b8cd6/en-iec-61754-2-2026",
        ),
    ),
    "st_estimate": Source(
        "estimate",
        "the ST plug's ferrule force when mated, its spring, its nut and slots, "
        "the adapter's barrel and studs",
        note="the public preview gives no figures; the force is the range the standards give the other Ø2.5 "
        "ferrule families (FC, SC: 7.8 to 11.8 N), the geometry a nut that couples in a quarter turn and "
        "holds in its notches",
    ),
    "fc_spring_rate": Source(
        "estimate",
        "rate and travel of an FC ferrule's spring",
        note="no public source gives them: the standard fixes the force when mated (7.8 to 11.8 N). 10 N/mm "
        "and 1.5 mm keep the mated force inside the travel; what a robot feels is the mated force, drawn in "
        "the standard's range",
    ),
}

DIAMETER = {  # preset: (source, range the source gives, mm) for the profile's diameter (height of a figure-8)
    "power_c13": ("h05vvf", 6.0, 7.6),
    "power_c7": ("h03vvh2f", 3.2, 3.9),
    "dc_barrel": ("thin_cord", None, None),
    "usb_c": ("usb_c_cable", 3.8, 5.2),
    "usb_micro": ("thin_cord", None, None),
    "usb_a_to_c": ("thin_cord", None, None),
    "ethernet": ("telegaertner_cat6", 5.2, 5.6),
    "hdmi": ("hdmi_cable", 7.1, 7.5),
    "audio_jack": ("thin_cord", None, None),
    "xlr_mic": ("mic_cable", 6.0, 6.6),
    "speaker_wire": ("speaker_cable", 2.6, 3.0),
    "m12_sensor": ("murr_m12", 4.275, 4.725),
    "ribbon_idc": ("3m_3365", 0.89, 0.89),  # the thickness; the pitch is the source's too
    "can_bus": ("can_cable", 8.1, 8.7),
    "da15": ("liycy", 6.9, 6.9),
    "db25": ("liycy", 8.4, 8.4),
    "vga": ("vga_cable", 9.0, 9.0),
    "m8_sensor": ("murr_m8", 4.275, 4.725),
    "servo_lead": ("hookup_wire", None, None),
    "jumper_wire": ("hookup_wire", None, None),
    "battery_lead": ("silicone_wire", 3.5, 4.1),
    "balance_lead": ("hookup_wire", None, None),
    "bnc_coax": ("rg58", 4.83, 5.07),
    "coiled_handset": ("thin_cord", None, None),
    "fiber_fc": ("fiber_simplex", 2.8, 3.2),
    "fiber_lc": ("fiber_simplex_2mm", 1.85, 2.15),
    "fiber_sc": ("fiber_simplex", 2.8, 3.2),
    "fiber_st": ("fiber_simplex", 2.8, 3.2),
    "sata_data": ("sata_cable", None, None),
    "displayport": ("dp_cable", 7.3, 7.5),
}

_PAIR = 2 * 32.7, 2 * 49.1  # two silicone wires, 14 or 12 AWG
WEIGHT = {  # preset: (source, range the source gives, g/m) for the linear density
    "power_c13": ("h05vvf", 60.0, 70.0),
    "power_c7": ("h03vvh2f", 32.0, 40.0),
    "dc_barrel": ("thin_cord", None, 28.0),  # under H03VVH2-F 2 × 0.5 mm²
    "usb_c": ("cable_weights", None, 143.0 / 4),
    "usb_micro": ("thin_cord", None, None),
    "usb_a_to_c": ("thin_cord", None, None),
    "ethernet": ("telegaertner_cat6", 33.0 * (1 - APPROXIMATE), 33.0 * (1 + APPROXIMATE)),
    "hdmi": ("cable_weights", None, 227.0 / 3),
    "audio_jack": ("thin_cord", None, None),
    "xlr_mic": ("mic_cable", 40.0, 56.0),
    "speaker_wire": ("speaker_cable", 37.0 * (1 - APPROXIMATE), 37.0 * (1 + APPROXIMATE)),
    "m12_sensor": ("murr_m12", 27.6, 36.3),
    "ribbon_idc": ("hookup_wire", 17.0, 22.0),
    "can_bus": ("can_cable", 68.0, 80.0),
    "da15": ("liycy", 86.0 * (1 - APPROXIMATE), 86.0 * (1 + APPROXIMATE)),
    "db25": ("liycy", 149.0 * (1 - APPROXIMATE), 149.0 * (1 + APPROXIMATE)),
    "vga": ("vga_cable", 84.0, 95.0),
    "m8_sensor": ("murr_m8", 32.01, 33.0),
    "servo_lead": ("hookup_wire", None, None),
    "jumper_wire": ("hookup_wire", None, None),
    "battery_lead": ("silicone_wire", *_PAIR),
    "balance_lead": ("hookup_wire", None, None),
    "bnc_coax": ("rg58", 36.0, 40.0),
    "coiled_handset": ("thin_cord", None, None),
    "fiber_fc": ("fiber_simplex", 9.0, 10.0),
    "fiber_lc": ("fiber_simplex_2mm", 3.6, 4.4),
    "fiber_sc": ("fiber_simplex", 9.0, 10.0),
    "fiber_st": ("fiber_simplex", 9.0, 10.0),
    "sata_data": ("sata_cable", None, None),
    "displayport": ("dp_cable", None, 184.0 / 3),  # under the 3 m cable with its connectors
}

FRICTION = {  # jacket: (source, range the source gives)
    "pvc": ("friction_table", 0.6, 0.7),  # soft plastic
    "tpe": ("friction_table", 0.6, 0.7),
    "lszh": ("friction_table", 0.6, 0.7),
    "silicone": ("friction_table", 0.85, 0.95),  # soft rubber
    "pur": ("pur_friction", None, 0.6),
}


BENDS = {  # preset: source of its smallest bending radius, when it gives one
    "m12_sensor": "sensor_bend",
    "m8_sensor": "sensor_bend",
    "bnc_coax": "rg58",
    "fiber_fc": "fiber_bend",
    "fiber_lc": "fiber_bend",
    "fiber_sc": "fiber_bend",
    "fiber_st": "fiber_bend",
}


@dataclass(frozen=True)
class Value:
    path: str  # where it is in the code: PRESETS.usb_c.linear_density.min
    value: float
    unit: str
    source: str  # a key of SOURCES
    low: float | None = None  # the range the source gives, when it gives one
    high: float | None = None


def _presets() -> list[Value]:
    out = []
    for key, p in PRESETS.items():
        kind, *dims = p["profile"]
        src, lo, hi = DIAMETER[key]
        name = f"PRESETS.{key}.profile"
        if kind == "flat":
            n, pitch, thickness = dims
            out.append(Value(f"{name}.pitch", pitch, "mm", src))
            out.append(Value(f"{name}.thickness", thickness, "mm", src, lo, hi))
        else:
            out.append(Value(f"{name}.d", dims[0], "mm", src, lo, hi))
        src, lo, hi = WEIGHT[key]
        for end, x in zip(("min", "max"), p["linear_density"], strict=True):
            out.append(Value(f"PRESETS.{key}.linear_density.{end}", x, "g/m", src, lo, hi))
        for end, x in zip(("min", "max"), p["youngs_modulus"], strict=True):
            out.append(Value(f"PRESETS.{key}.youngs_modulus.{end}", x, "MPa", "stiffness"))
        out.append(Value(f"PRESETS.{key}.tolerance", p["tolerance"], "", "length_tolerance"))
        for length in p["lengths"]:
            out.append(Value(f"PRESETS.{key}.lengths.{length:g}", length, "m", "retail_lengths"))
        if "bend" in p:
            out.append(Value(f"PRESETS.{key}.bend", p["bend"], "mm", BENDS[key], p["bend"]))
        if "coil" in p:
            c = p["coil"]
            out.append(Value(f"PRESETS.{key}.coil.diameter", c["diameter"], "mm", "coiled_cord"))
            out.append(Value(f"PRESETS.{key}.coil.pitch", c["pitch"], "× wire", "coiled_cord"))
            for end, x in zip(("min", "max"), c["leads"], strict=True):
                out.append(Value(f"PRESETS.{key}.coil.leads.{end}", x, "mm", "coiled_cord"))
    return out


def _materials() -> list[Value]:
    out = [Value("POISSON", POISSON, "", "poisson")]
    for key, j in JACKETS.items():
        src, lo, hi = FRICTION[key]
        out.append(Value(f"JACKETS.{key}.friction", j["friction"], "", src, lo, hi))
        out.append(Value(f"JACKETS.{key}.restitution", j["restitution"], "", "restitution"))
    out += [
        Value("CONNECTOR_FRICTION", CONNECTOR_FRICTION, "", "friction_table", 0.3, 0.4),  # hard plastic
        Value("CONNECTOR_RESTITUTION", CONNECTOR_RESTITUTION, "", "restitution"),
        Value("leadin.SIZE", leadin.SIZE * 1e3, "mm", "lead_in"),
        Value("leadin.SLOPE", leadin.SLOPE, "", "lead_in"),
        Value("cable.STRIP_INSULATION", cable.STRIP_INSULATION * 1e3, "mm", "strip"),
        Value("cable.STRIP_COPPER", cable.STRIP_COPPER * 1e3, "mm", "strip"),
        Value("cable.BEND", cable.BEND, "× width", "bend_radius", 4, 4),
    ]
    for key, spec in CONNECTORS.items():
        out.append(Value(f"CONNECTORS.{key}.density", spec.density, "kg/m³", "connector_body"))
        out.append(Value(f"CONNECTORS.{key}.clearance", spec.clearance, "mm", "connector_body"))
        if spec.opening is not None:
            (wlo, whi), (hlo, hhi) = spec.outer_clearance_range()
            cx, cy = spec.outer_clearance
            src = spec.opening.source
            out.append(Value(f"CONNECTORS.{key}.clearance_width", cx, "mm", src, wlo, whi))
            out.append(Value(f"CONNECTORS.{key}.clearance_height", cy, "mm", src, hlo, hhi))
        m = spec.mating
        if m is not None:  # the published limits, each a value of its own
            for name, value in (
                ("insertion.min", m.insertion[0]),
                ("insertion.max", m.insertion[1]),
                ("extraction.min", m.extraction[0]),
                ("extraction.max", m.extraction[1]),
                ("latched_min", m.latched_min),
            ):
                if value is not None:
                    out.append(Value(f"CONNECTORS.{key}.mating.{name}", value, "N", m.source))
    out += [
        Value("fc.SPRING_FORCE.min", fc.SPRING_FORCE[0], "N", "fc_interface", 7.8, 11.8),
        Value("fc.SPRING_FORCE.max", fc.SPRING_FORCE[1], "N", "fc_interface", 7.8, 11.8),
        Value("fc.PITCH", fc.PITCH * 1e3, "mm", "fc_interface", 0.75, 0.75),
        Value("fc.MAJOR", fc.MAJOR * 1e3, "mm", "fc_interface", 8.0, 8.0),
        Value("fc.FERRULE_RADIUS", fc.FERRULE_RADIUS * 2e3, "mm (Ø)", "fc_interface", 2.5, 2.5),
        Value("fc.KEY_WIDTH", fc.KEY_WIDTH * 1e3, "mm", "fc_interface", None, 2.14),
        Value("fc.SPRING_RATE", fc.SPRING_RATE * 1e-3, "N/mm", "fc_spring_rate"),
        Value("fc.FERRULE_TRAVEL", fc.FERRULE_TRAVEL * 1e3, "mm", "fc_spring_rate"),
        Value("lc.SPRING_FORCE.min", lc.SPRING_FORCE[0], "N", "lc_interface", 5.0, 6.0),
        Value("lc.SPRING_FORCE.max", lc.SPRING_FORCE[1], "N", "lc_interface", 5.0, 6.0),
        Value("lc.FERRULE_RADIUS", lc.FERRULE_RADIUS * 2e3, "mm (Ø)", "lc_interface", 1.2485, 1.2495),
        Value("lc.SPRING_RATE", lc.SPRING_RATE * 1e-3, "N/mm", "lc_latch"),
        Value("lc.FERRULE_TRAVEL", lc.FERRULE_TRAVEL * 1e3, "mm", "lc_latch"),
        Value("lc.LATCH_RATE", lc.LATCH_RATE, "N m/rad", "lc_latch"),
        Value("sc.SPRING_FORCE.min", sc.SPRING_FORCE[0], "N", "sc_interface", 7.8, 11.8),
        Value("sc.SPRING_FORCE.max", sc.SPRING_FORCE[1], "N", "sc_interface", 7.8, 11.8),
        Value("sc.FERRULE_RADIUS", sc.FERRULE_RADIUS * 2e3, "mm (Ø)", "sc_interface", 2.5, 2.5),
        Value("sc.SPRING_RATE", sc.SPRING_RATE * 1e-3, "N/mm", "sc_latch"),
        Value("sc.FERRULE_TRAVEL", sc.FERRULE_TRAVEL * 1e3, "mm", "sc_latch"),
        Value("sc.ARM_RATE", sc.ARM_RATE, "N m/rad", "sc_latch"),
        Value("st.FERRULE_RADIUS", st.FERRULE_RADIUS * 2e3, "mm (Ø)", "st_interface", 2.5, 2.5),
        Value("st.SPRING_FORCE.min", st.SPRING_FORCE[0], "N", "st_estimate"),
        Value("st.SPRING_FORCE.max", st.SPRING_FORCE[1], "N", "st_estimate"),
        Value("st.SPRING_RATE", st.SPRING_RATE * 1e-3, "N/mm", "st_estimate"),
        Value("st.TURN", st.TURN, "degrees", "st_estimate"),
        Value("dp.WIDTH", dp.WIDTH, "mm", "dp_shell", 16.10, 16.10),
        Value("dp.HEIGHT", dp.HEIGHT, "mm", "dp_shell", 4.76, 4.76),
        Value("dp.LATCHED_MIN", dp.LATCHED_MIN, "N", "dp_mating", 49.0, 49.0),
        Value("dp.ARM_RATE", dp.ARM_RATE, "N m/rad", "dp_latch"),
        Value("dp.CHAMFER", dp.CHAMFER, "mm", "dp_latch"),
        Value("dp.BUTTON_RATE", dp.BUTTON_RATE * 1e-3, "N/mm", "dp_latch"),
        Value("rj45.LATCH_RATE", rj45.LATCH_RATE, "N m/rad", "rj45_latch"),
        Value("rj45.LATCHED_MIN", rj45.LATCHED_MIN, "N", "rj45_mating", 89.0, 89.0),
        Value("bnc.TWIST", CONNECTORS["bnc"].twist, "degrees", "bnc_bayonet"),
        Value("bnc.SLEEVE_FRICTION", bnc.SLEEVE_FRICTION, "N m", "bnc_bayonet"),
        Value("sata.PITCH", sata.PITCH * 1e3, "mm", "sata_pitch", 1.27, 1.27),
        Value("sata.LATCH_RATE", sata.LATCH_RATE, "N m/rad", "sata_latch"),
        Value("sata.REST", sata.REST, "rad", "sata_latch"),
        Value("sata.LATCH_STRENGTH", sata.LATCH_STRENGTH, "N", "sata_latch"),
    ]
    for kind in ("external", "internal"):
        lo, hi = threads.clearance_range(kind, fc.PITCH, fc.MAJOR)
        for end, x in (("min", lo), ("max", hi)):
            out.append(
                Value(f"threads.clearance_range.{kind}.{end} (M8 × 0.75)", x * 1e3, "mm", "thread_fit")
            )
    return out


def values() -> list[Value]:
    """Every physical value of the generator, with its source (connector dimensions: connectors())."""
    return _presets() + _materials()


def connectors() -> list[tuple[str, str, list, list]]:
    """(key, standard, published figures used, dimensions not from a source) for each connector family."""
    return [(key, s.standard, list(s.sources), list(s.approximate)) for key, s in CONNECTORS.items()]


# Numbers in the code that are not about the real world, and so have no source: what they are.
NOT_PHYSICAL = {
    "PRESETS.*.lengths weights, layouts, ends, colors": "how often each nominal length, layout, end and "
    "colour is drawn: a choice, declared in docs/variation.md",
    "generator.DEFAULT_LENGTH": "the length generated when none is asked for (1 m): a choice",
    "centerline.LOOPS, MIN_LOOPS, HAND, MIN_BEND": "how a coil is drawn (three loops when the cable is long "
    "enough, one and a half at least, the smallest 6 cm across): a choice",
    "cable.DAMPING_TIME": "the joints' damping as a time constant: a simulation setting (docs/physics.md)",
    "physx.CONTACT_OFFSET, REST_OFFSET, POSITION_ITERATIONS, VELOCITY_ITERATIONS, "
    "MAX_DEPENETRATION_VELOCITY": "solver settings of the PhysX layer",
    "articulation.STEP, PERIOD": "the armature the engine layers give each joint, sized as the MuJoCo "
    "model's (sim/mujoco_model.py) for a physics step of 1/120 s: an engine setting",
    "newton.ARMATURE_DT, ARMATURE_PERIOD": "the armature the Newton layer adds to each segment's "
    "inertia, sized as the MuJoCo model's (sim/mujoco_model.py): an engine setting",
    "newton.FLAT_PERIOD": "how far the stiff axis of a flat cable may turn per step in Newton, which "
    "takes one armature for all the axes of a joint: an engine setting",
    "newton.LIMIT": "the rotation limit the Newton layer adds between segments (±170°), wide enough "
    "never to be reached: an engine setting, not a property of the cable",
    "JACKETS.*.roughness, connectors colours, SHELL_WALL": "render appearance, not a physical property",
    "bnc.SLEEVE_DAMPING, the latches' and buttons' joint damping": "numerical damping that settles a "
    "moving part, not a property of the connector",
    "connectors.TWIST_STEP": "how finely a bayonet's turn is sampled to cut its receptacle",
    "declared.CLIP": "the length's normal draw is kept within ±2.5 standard deviations: a choice",
}


def _fmt(x) -> str:
    return "" if x is None else f"{x:.4g}"


def table() -> str:
    """The Markdown tables of docs/sources.md."""
    out = ["| Value | | Unit | Range the source gives | Source |", "|---|---|---|---|---|"]
    for v in values():
        span = f"{_fmt(v.low)} to {_fmt(v.high)}" if v.low is not None or v.high is not None else ""
        span = "" if span == " to " else span.strip()
        out.append(f"| `{v.path}` | {v.value:g} | {v.unit} | {span} | [{v.source}](#{v.source}) |")
    out += ["", "### Connector dimensions", ""]
    out += ["| Family | Standard | Published figures used | Not from a source |", "|---|---|---|---|"]
    for key, standard, used, approx in connectors():
        out.append(f"| `{key}` | {standard} | {'; '.join(used)} | {'; '.join(approx)} |")
    out += ["", "### Sources", ""]
    for key, s in SOURCES.items():
        links = ", ".join(f"<{u}>" for u in s.urls)
        note = f" Estimate: {s.note}." if s.note else ""
        line = f'- <a id="{key}"></a>**{key}** ({s.kind}): {s.title}.{note}'
        out.append(line + (f" {links}" if links else ""))
    out += ["", "### Numbers that are not physical values", ""]
    out += [f"- `{name}`: {why}." for name, why in NOT_PHYSICAL.items()]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    print(table())
