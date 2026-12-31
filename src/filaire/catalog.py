"""Cable presets: what kind of cable is generated.

Each preset describes *distributions*, not a single cable:

- profile: cross-section of the cable, in mm: ("round", d), ("figure8", d)
  (two round cores side by side, as zip cord), ("flat", n, pitch, thickness)
  (ribbon); a coiled cord adds `coil`;
- conductors: insulation colours of the cores (sRGB), shown when an end is
  stripped;
- jacket: jacket material (see JACKETS) and colours drawn per cable;
- lengths: nominal lengths in m with weights; tolerance: relative standard
  deviation of the actual length;
- youngs_modulus: range of the *effective* Young's modulus of the whole
  cable (jacket, insulation, conductors) in MPa; the bending stiffness is
  E·I of the profile, the torsional one G·J with G = E / (2 (1 + ν));
- linear_density: range in g/m;
- layouts: how the cable lies on the ground, with weights (see centerline.py);
- ends: for each end, the variants with weights; `<connector>_plug` is the
  part that enters, `<connector>_inline` the receptacle on a cable (the
  female end of an extension or a coupler), `cut` a clean cut, `stripped` a
  stripped end with the cores out. Every variant listed is authored in the
  OpenUSD file (a variant set per end); the weights only choose which one is
  selected.
- stripes (optional, flat and figure-8 cables): for a jacket colour, the colour of each
  wire across the width (a servo lead drawn "brown" has brown, red and orange wires);
- bend (optional): the smallest bending radius at rest in mm, for a cable whose
  datasheet asks for more than most (cable.BEND): how tight it can be coiled;
- coil (coiled cords): mean coil diameter in mm, coiled lengths in m, pitch
  as a multiple of the wire size (close-wound ≈ 1).

Every number that describes a real cable names its source in sources.py
(docs/sources.md): a manufacturer's datasheet for the diameter and the weight
of the cables that have one, otherwise an estimate with what it rests on. The
stiffness is an estimate for every preset: nothing is calibrated yet (see the
README).
"""

from __future__ import annotations

CATEGORIES = ["Power", "Data", "Audio", "Industrial", "Robotics", "Lab", "Telephone", "Fibre optics"]

POISSON = 0.45  # jacket polymers and stranded conductors, order of magnitude

JACKETS = {
    "pvc": {"label": "PVC", "friction": 0.6, "restitution": 0.1, "roughness": 0.55},
    "tpe": {"label": "TPE", "friction": 0.7, "restitution": 0.15, "roughness": 0.6},
    "pur": {"label": "PUR", "friction": 0.5, "restitution": 0.1, "roughness": 0.45},
    "lszh": {"label": "LSZH", "friction": 0.6, "restitution": 0.1, "roughness": 0.6},
    "silicone": {"label": "Silicone", "friction": 0.9, "restitution": 0.1, "roughness": 0.5},
}

# connector plastic and metal, for the physics material of the ends
CONNECTOR_FRICTION = 0.4
CONNECTOR_RESTITUTION = 0.2

_POWER_CORES = ["#7b4a2a", "#2a5fa8", "#c9b52a"]  # brown, blue, green-yellow (drawn yellow)
_BLACKS = ["#1c1c1c", "#202326"]
_PAIRS = ["#e88a2a", "#f2f2f2", "#2e8b3a", "#f2f2f2", "#2a5fa8", "#f2f2f2", "#7b4a2a", "#f2f2f2"]

PRESETS = {
    # ------------------------------------------------------------- Power
    "power_c13": {
        "category": "Power",
        "label": "Power cord, CEE 7/7 to IEC C13",
        "profile": ("round", 6.4),
        "conductors": _POWER_CORES,
        "jacket": "pvc",
        "colors": _BLACKS + ["#e9e9e6", "#8a8d91"],
        "lengths": {1.0: 0.2, 1.5: 0.3, 1.8: 0.3, 2.0: 0.2},
        "tolerance": 0.01,
        "youngs_modulus": (60.0, 120.0),
        "linear_density": (60.0, 70.0),
        "layouts": {"slack": 0.6, "coil": 0.25, "straight": 0.15},
        "ends": {
            "a": {"c13_plug": 1.0},
            "b": {"cee77_plug": 0.7, "c13_inline": 0.2, "stripped": 0.1},
        },
    },
    "power_c7": {
        "category": "Power",
        "label": "Figure-8 power cord, Europlug to IEC C7",
        "profile": ("figure8", 3.2),
        "conductors": _POWER_CORES[:2],
        "jacket": "pvc",
        "colors": _BLACKS + ["#e9e9e6"],
        "lengths": {1.5: 0.6, 1.8: 0.4},
        "tolerance": 0.01,
        "youngs_modulus": (50.0, 100.0),
        "linear_density": (32.0, 40.0),
        "layouts": {"slack": 0.7, "coil": 0.15, "straight": 0.15},
        "ends": {"a": {"c7_plug": 1.0}, "b": {"cee716_plug": 0.85, "stripped": 0.15}},
    },
    "dc_barrel": {
        "category": "Power",
        "label": "DC power cord, coaxial barrel plug",
        "profile": ("figure8", 2.4),
        "conductors": ["#c0392b", "#1c1c1c"],
        "jacket": "pvc",
        "colors": _BLACKS + ["#f0f0ee"],
        "lengths": {1.0: 0.3, 1.5: 0.4, 1.8: 0.3},
        "tolerance": 0.01,
        "youngs_modulus": (50.0, 100.0),
        "linear_density": (17.0, 22.0),
        "layouts": {"slack": 0.6, "coil": 0.25, "straight": 0.15},
        # the adapter side (power brick) is not modelled: a stripped or cut end, or an extension jack
        "ends": {
            "a": {"dc5521_plug": 0.5, "dc5525_plug": 0.3, "dc4017_plug": 0.2},
            "b": {"stripped": 0.5, "cut": 0.2, "dc5521_inline": 0.3},
        },
    },
    # -------------------------------------------------------------- Data
    "usb_c": {
        "category": "Data",
        "label": "USB-C to USB-C",
        "profile": ("round", 4.0),
        "conductors": ["#c0392b", "#1c1c1c", "#2e8b3a", "#f2f2f2"],
        "jacket": "tpe",
        "colors": _BLACKS + ["#f0f0ee", "#9aa0a6"],
        "lengths": {0.5: 0.2, 1.0: 0.5, 2.0: 0.3},
        "tolerance": 0.01,
        "youngs_modulus": (40.0, 90.0),
        "linear_density": (20.0, 30.0),
        "layouts": {"slack": 0.6, "coil": 0.2, "straight": 0.2},
        "ends": {"a": {"usb_c_plug": 1.0}, "b": {"usb_c_plug": 0.8, "usb_c_inline": 0.2}},
    },
    "usb_micro": {
        "category": "Data",
        "label": "USB-A to Micro-B",
        "profile": ("round", 3.5),
        "conductors": ["#c0392b", "#1c1c1c", "#2e8b3a", "#f2f2f2"],
        "jacket": "pvc",
        "colors": _BLACKS + ["#f0f0ee"],
        "lengths": {0.5: 0.3, 1.0: 0.5, 2.0: 0.2},
        "tolerance": 0.01,
        "youngs_modulus": (40.0, 90.0),
        "linear_density": (17.0, 23.0),
        "layouts": {"slack": 0.6, "coil": 0.2, "straight": 0.2},
        "ends": {"a": {"usb_a_plug": 1.0}, "b": {"usb_micro_plug": 1.0}},
    },
    "usb_a_to_c": {
        "category": "Data",
        "label": "USB-A to USB-C",
        "profile": ("round", 3.8),
        "conductors": ["#c0392b", "#1c1c1c", "#2e8b3a", "#f2f2f2"],
        "jacket": "tpe",
        "colors": _BLACKS + ["#f0f0ee"],
        "lengths": {1.0: 0.6, 2.0: 0.4},
        "tolerance": 0.01,
        "youngs_modulus": (40.0, 90.0),
        "linear_density": (18.0, 26.0),
        "layouts": {"slack": 0.6, "coil": 0.2, "straight": 0.2},
        "ends": {"a": {"usb_a_plug": 1.0}, "b": {"usb_c_plug": 1.0}},
    },
    "ethernet": {
        "category": "Data",
        "label": "Ethernet patch cord, Cat 6 RJ45",
        "profile": ("round", 5.4),
        "conductors": _PAIRS,
        "jacket": "pvc",
        "colors": ["#2a6fbf", "#9aa0a6", "#e3c22a", "#c0392b", "#2e8b3a", "#1c1c1c"],
        "lengths": {0.5: 0.2, 1.0: 0.3, 2.0: 0.3, 3.0: 0.2},
        "tolerance": 0.005,
        "youngs_modulus": (80.0, 150.0),
        "linear_density": (30.0, 36.0),
        "layouts": {"slack": 0.6, "coil": 0.25, "straight": 0.15},
        "ends": {"a": {"rj45_plug": 1.0}, "b": {"rj45_plug": 0.85, "rj45_inline": 0.15}},
    },
    "hdmi": {
        "category": "Data",
        "label": "HDMI cable, type A",
        "profile": ("round", 7.3),
        "conductors": ["#c0392b", "#2e8b3a", "#2a5fa8", "#f2f2f2", "#1c1c1c"],
        "jacket": "pvc",
        "colors": _BLACKS,
        "lengths": {1.0: 0.3, 1.5: 0.3, 2.0: 0.4},
        "tolerance": 0.01,
        "youngs_modulus": (80.0, 160.0),
        "linear_density": (60.0, 75.0),
        "layouts": {"slack": 0.6, "coil": 0.25, "straight": 0.15},
        "ends": {"a": {"hdmi_a_plug": 1.0}, "b": {"hdmi_a_plug": 0.85, "hdmi_a_inline": 0.15}},
    },
    # ------------------------------------------------------------- Audio
    "audio_jack": {
        "category": "Audio",
        "label": "3.5 mm audio cable (jack to jack)",
        "profile": ("round", 3.5),
        "conductors": ["#c0392b", "#f2f2f2", "#b87333"],
        "jacket": "tpe",
        "colors": _BLACKS + ["#f0f0ee", "#c0392b"],
        "lengths": {0.5: 0.2, 1.0: 0.5, 2.0: 0.3},
        "tolerance": 0.01,
        "youngs_modulus": (30.0, 70.0),
        "linear_density": (12.0, 20.0),
        "layouts": {"slack": 0.65, "coil": 0.2, "straight": 0.15},
        "ends": {"a": {"jack35_plug": 1.0}, "b": {"jack35_plug": 0.8, "jack35_inline": 0.2}},
    },
    "xlr_mic": {
        "category": "Audio",
        "label": "Microphone cable, XLR3 female to male",
        "profile": ("round", 6.0),
        "conductors": ["#c0392b", "#f2f2f2"],
        "jacket": "pvc",
        "colors": _BLACKS,
        "lengths": {3.0: 0.4, 5.0: 0.4, 10.0: 0.2},
        "tolerance": 0.01,
        "youngs_modulus": (20.0, 50.0),
        "linear_density": (40.0, 56.0),
        "layouts": {"coil": 0.5, "slack": 0.4, "straight": 0.1},
        "ends": {"a": {"xlr3_plug": 1.0}, "b": {"xlr3_inline": 1.0}},
    },
    "speaker_wire": {
        "category": "Audio",
        "label": "Speaker wire 2 × 1.5 mm² (zip cord)",
        "profile": ("figure8", 3.0),
        "conductors": ["#c0392b", "#1c1c1c"],
        "jacket": "pvc",
        "colors": ["#d9d4c8", "#1c1c1c", "#c0392b"],
        "lengths": {2.0: 0.4, 3.0: 0.4, 5.0: 0.2},
        "tolerance": 0.02,
        "youngs_modulus": (40.0, 90.0),
        "linear_density": (34.0, 40.0),
        "layouts": {"slack": 0.6, "coil": 0.3, "straight": 0.1},
        "ends": {"a": {"stripped": 0.7, "cut": 0.3}, "b": {"stripped": 0.7, "cut": 0.3}},
    },
    # -------------------------------------------------------- Industrial
    "m12_sensor": {
        "category": "Industrial",
        "label": "Sensor cable, M12 A-coded female, open end",
        "profile": ("round", 4.5),
        "bend": 22.5,
        "conductors": ["#7b4a2a", "#f2f2f2", "#2a5fa8", "#1c1c1c"],
        "jacket": "pur",
        "colors": ["#3a3f45", "#e88a2a", "#8a8d91"],
        "lengths": {2.0: 0.5, 5.0: 0.5},
        "tolerance": 0.01,
        "youngs_modulus": (50.0, 100.0),
        "linear_density": (28.0, 36.0),
        "layouts": {"coil": 0.5, "slack": 0.4, "straight": 0.1},
        "ends": {"a": {"m12a_plug": 1.0}, "b": {"stripped": 0.8, "cut": 0.2}},
    },
    "ribbon_idc": {
        "category": "Industrial",
        "label": "Ribbon cable 10-way, IDC 2 × 5 sockets",
        "profile": ("flat", 10, 1.27, 0.89),
        "conductors": ["#c0392b"] + ["#9aa0a6"] * 9,
        "jacket": "pvc",
        "colors": ["#9aa0a6", "#8a8d91"],
        # wire 1 marked red, as on real ribbon cables
        "stripes": {c: ["#c0392b"] + [c] * 9 for c in ("#9aa0a6", "#8a8d91")},
        "lengths": {0.15: 0.4, 0.3: 0.4, 0.5: 0.2},
        "tolerance": 0.02,
        "youngs_modulus": (150.0, 300.0),
        "linear_density": (17.0, 22.0),
        "layouts": {"straight": 0.5, "slack": 0.5},
        "ends": {"a": {"idc10_plug": 1.0}, "b": {"idc10_plug": 0.9, "cut": 0.1}},
    },
    "can_bus": {
        "category": "Industrial",
        "label": "CAN bus cable, D-sub 9 female (DE-9)",
        "profile": ("round", 8.4),
        "conductors": ["#f2f2f2", "#2a5fa8", "#c0392b", "#1c1c1c"],  # CAN_H, CAN_L, V+, V−
        "jacket": "pur",
        "colors": ["#6b4fa0", "#8a8d91", "#1c1c1c"],
        "lengths": {0.5: 0.2, 1.0: 0.3, 2.0: 0.3, 5.0: 0.2},
        "tolerance": 0.01,
        "youngs_modulus": (60.0, 120.0),
        "linear_density": (68.0, 80.0),
        "layouts": {"slack": 0.5, "coil": 0.4, "straight": 0.1},
        "ends": {
            "a": {"dsub9_plug": 1.0},
            "b": {"dsub9_plug": 0.6, "dsub9_inline": 0.25, "stripped": 0.15},
        },
    },
    # ---------------------------------------------------------- Robotics
    "da15": {
        "category": "Industrial",
        "label": "D-sub 15 cable, DA-15 female, open end",
        "profile": ("round", 6.9),
        "conductors": ["#f2f2f2", "#7b4a2a", "#2e8b3a", "#c9b52a"],
        "jacket": "pvc",
        "colors": ["#8a8d91", "#1c1c1c"],
        "lengths": {1.0: 0.3, 2.0: 0.4, 5.0: 0.3},
        "tolerance": 0.01,
        "youngs_modulus": (60.0, 120.0),
        "linear_density": (77.4, 94.6),
        "layouts": {"slack": 0.5, "coil": 0.4, "straight": 0.1},
        "ends": {"a": {"dsub15_plug": 1.0}, "b": {"stripped": 0.8, "cut": 0.2}},
    },
    "db25": {
        "category": "Data",
        "label": "D-sub 25 cable (serial, parallel), DB-25 female",
        "profile": ("round", 8.4),
        "conductors": ["#f2f2f2", "#7b4a2a", "#2e8b3a", "#c9b52a", "#8a8d91", "#e05a9a"],
        "jacket": "pvc",
        "colors": ["#d9d4c7", "#8a8d91", "#1c1c1c"],
        "lengths": {1.8: 0.4, 3.0: 0.3, 5.0: 0.3},
        "tolerance": 0.01,
        "youngs_modulus": (60.0, 120.0),
        "linear_density": (134.1, 163.9),
        "layouts": {"slack": 0.5, "coil": 0.4, "straight": 0.1},
        "ends": {"a": {"dsub25_plug": 1.0}, "b": {"dsub25_plug": 0.6, "dsub25_inline": 0.4}},
    },
    "vga": {
        "category": "Data",
        "label": "VGA monitor cable, DE-15 male",
        "profile": ("round", 9.0),
        "conductors": ["#c0392b", "#2e8b3a", "#2a5fa8", "#1c1c1c"],  # the three coax lines, sync
        "jacket": "pvc",
        "colors": ["#1c1c1c", "#d9d4c7"],
        "lengths": {1.0: 0.2, 1.8: 0.5, 5.0: 0.3},
        "tolerance": 0.01,
        "youngs_modulus": (60.0, 120.0),
        "linear_density": (84.0, 95.0),
        "layouts": {"slack": 0.5, "coil": 0.4, "straight": 0.1},
        "ends": {"a": {"de15_plug": 1.0}, "b": {"de15_plug": 0.85, "de15_inline": 0.15}},
    },
    "displayport": {
        "category": "Data",
        "label": "DisplayPort cable, latching",
        "profile": ("round", 7.3),
        "conductors": ["#c0392b", "#2e8b3a", "#2a5fa8", "#f2f2f2", "#1c1c1c"],
        "jacket": "pvc",
        "colors": _BLACKS,
        "lengths": {1.0: 0.3, 2.0: 0.5, 3.0: 0.2},
        "tolerance": 0.01,
        "youngs_modulus": (80.0, 160.0),
        "linear_density": (50.0, 60.0),
        "layouts": {"slack": 0.6, "coil": 0.25, "straight": 0.15},
        "ends": {"a": {"dp_plug": 1.0}, "b": {"dp_plug": 1.0}},
    },
    "sata_data": {
        "category": "Data",
        "label": "SATA data cable, latching (7 positions)",
        # 2 shielded pairs and 3 drains side by side in a flat twinax jacket
        "profile": ("flat", 7, 1.2, 1.6),
        "conductors": ["#9aa0a6", "#b87333", "#b87333", "#9aa0a6", "#b87333", "#b87333", "#9aa0a6"],
        "jacket": "pvc",
        "colors": ["#c0392b", "#1c1c1c", "#2a6fbf"],
        "lengths": {0.5: 0.6, 1.0: 0.4},
        "tolerance": 0.01,
        "youngs_modulus": (100.0, 250.0),
        "linear_density": (15.0, 22.0),
        # no coil: a flat cable coiled flat on the ground is bent edgewise (generator.py, coils)
        "layouts": {"slack": 0.7, "straight": 0.3},
        "ends": {"a": {"sata_plug": 1.0}, "b": {"sata_plug": 1.0}},
    },
    "m8_sensor": {
        "category": "Industrial",
        "label": "Sensor cable, M8 A-coded female (3 or 4 pins), open end",
        "profile": ("round", 4.5),
        "bend": 22.5,
        "conductors": ["#7b4a2a", "#1c1c1c", "#2a5fa8", "#f2f2f2"],
        "jacket": "pur",
        "colors": ["#1c1c1c", "#8a8d91", "#e88a2a"],
        "lengths": {2.0: 0.5, 5.0: 0.5},
        "tolerance": 0.01,
        "youngs_modulus": (50.0, 100.0),
        "linear_density": (32.01, 33.0),
        "layouts": {"coil": 0.5, "slack": 0.4, "straight": 0.1},
        "ends": {"a": {"m8a4_plug": 0.6, "m8a3_plug": 0.4}, "b": {"stripped": 0.8, "cut": 0.2}},
    },
    "servo_lead": {
        "category": "Robotics",
        "label": "Servo lead, 3-pin 2.54 mm",
        "profile": ("flat", 3, 1.05, 1.05),
        "conductors": ["#7b4a2a", "#c0392b", "#e88a2a"],  # ground, power, signal
        "jacket": "pvc",
        "colors": ["#7b4a2a", "#1c1c1c"],
        "stripes": {
            "#7b4a2a": ["#7b4a2a", "#c0392b", "#e88a2a"],  # brown, red, orange
            "#1c1c1c": ["#1c1c1c", "#c0392b", "#f2f2f2"],  # black, red, white
        },
        "lengths": {0.15: 0.3, 0.3: 0.5, 0.5: 0.2},
        "tolerance": 0.02,
        "youngs_modulus": (30.0, 60.0),
        "linear_density": (6.0, 7.5),
        "layouts": {"slack": 0.6, "coil": 0.2, "straight": 0.2},
        # the servo itself is not modelled: its lead ends cut, or is an extension
        "ends": {
            "a": {"servo3_plug": 1.0},
            "b": {"servo3_inline": 0.5, "cut": 0.3, "stripped": 0.2},
        },
    },
    "jumper_wire": {
        "category": "Robotics",
        "label": "Jumper wire, 2.54 mm pin or socket",
        "profile": ("round", 1.3),
        "conductors": ["#c47a3d"],
        "jacket": "pvc",
        "colors": ["#c0392b", "#1c1c1c", "#e3c22a", "#2e8b3a", "#2a5fa8", "#e88a2a", "#f2f2f2", "#7d4fa0"],
        "lengths": {0.1: 0.3, 0.2: 0.5, 0.3: 0.2},
        "tolerance": 0.03,
        "youngs_modulus": (30.0, 80.0),
        "linear_density": (2.4, 2.9),
        "layouts": {"slack": 0.7, "straight": 0.3},
        "ends": {
            "a": {"pin_m_plug": 0.5, "pin_f_plug": 0.5},
            "b": {"pin_m_plug": 0.5, "pin_f_plug": 0.3, "pin_m_inline": 0.2},
        },
    },
    "battery_lead": {
        "category": "Robotics",
        "label": "Battery lead, high-current DC plug (3.5 mm bullets)",
        "profile": ("figure8", 4.0),
        "conductors": ["#c0392b", "#1c1c1c"],
        "jacket": "silicone",
        "colors": ["#c0392b"],
        "stripes": {"#c0392b": ["#c0392b", "#1c1c1c"]},
        "lengths": {0.1: 0.3, 0.15: 0.3, 0.3: 0.4},
        "tolerance": 0.03,
        "youngs_modulus": (10.0, 25.0),
        "linear_density": (66.0, 80.0),
        "layouts": {"slack": 0.7, "straight": 0.3},  # too short to coil
        # a pack's lead (female plug) soldered to the cells, or an extension with the male plug
        "ends": {
            "a": {"batt35_plug": 1.0},
            "b": {"stripped": 0.5, "batt35_inline": 0.5},
        },
    },
    "balance_lead": {
        "category": "Robotics",
        "label": "Balance lead 4S, 5-pin 2.5 mm",
        "profile": ("flat", 5, 1.2, 1.2),
        "conductors": ["#1c1c1c", "#c0392b", "#c0392b", "#c0392b", "#c0392b"],
        "jacket": "silicone",
        "colors": ["#c0392b"],
        "stripes": {"#c0392b": ["#1c1c1c", "#c0392b", "#c0392b", "#c0392b", "#c0392b"]},
        "lengths": {0.08: 0.4, 0.1: 0.4, 0.15: 0.2},
        "tolerance": 0.03,
        "youngs_modulus": (10.0, 25.0),
        "linear_density": (18.0, 23.0),
        "layouts": {"slack": 0.6, "straight": 0.4},
        "ends": {"a": {"bal5_plug": 1.0}, "b": {"stripped": 0.8, "cut": 0.2}},
    },
    # --------------------------------------------------------------- Lab
    "bnc_coax": {
        "category": "Lab",
        "label": "Coaxial lead 50 Ω (RG-58), BNC",
        "profile": ("round", 4.95),
        "bend": 25.0,
        "conductors": ["#c47a3d"],
        "jacket": "pvc",
        "colors": ["#1c1c1c", "#2a5fa8", "#c0392b"],
        "lengths": {0.5: 0.3, 1.0: 0.4, 2.0: 0.3},
        "tolerance": 0.01,
        # stiffer than most cords: solid dielectric and braided shield
        "youngs_modulus": (150.0, 250.0),
        "linear_density": (36.0, 40.0),
        "layouts": {"slack": 0.6, "coil": 0.3, "straight": 0.1},
        "ends": {
            "a": {"bnc_plug": 1.0},
            "b": {"bnc_plug": 0.7, "bnc_inline": 0.15, "stripped": 0.15},
        },
    },
    # --------------------------------------------------------- Telephone
    "coiled_handset": {
        "category": "Telephone",
        "label": "Coiled handset cord, RJ9 (4P4C)",
        "profile": ("round", 2.8),
        "conductors": ["#c0392b", "#2e8b3a", "#e3c22a", "#1c1c1c"],
        "jacket": "pvc",
        "colors": _BLACKS + ["#e9e4d8", "#9aa0a6"],
        "lengths": {0.25: 0.5, 0.35: 0.5},  # coiled (relaxed) length
        "tolerance": 0.03,
        "youngs_modulus": (30.0, 60.0),
        "linear_density": (9.0, 12.0),  # of the wire itself
        "layouts": {"straight": 0.4, "slack": 0.6},
        # leads: straight wire between each plug and the coil, mm (drawn per end)
        "coil": {"diameter": 8.5, "pitch": 1.05, "leads": (40.0, 80.0)},
        "ends": {"a": {"rj9_plug": 1.0}, "b": {"rj9_plug": 1.0}},
    },
    # ----------------------------------------------------------- Fibre
    "fiber_fc": {
        "category": "Fibre optics",
        "label": "Fibre patch cord, simplex Ø3 mm, FC/PC",
        "profile": ("round", 3.0),
        "bend": 30.0,
        "conductors": ["#f2f0ea"],  # the 900 µm tight buffer
        "jacket": "lszh",
        "colors": ["#e8c62c", "#e07b2a", "#3fb8c9"],  # single-mode yellow, OM1/OM2 orange, OM3 aqua
        "lengths": {1.0: 0.4, 2.0: 0.35, 3.0: 0.25},
        "tolerance": 0.01,
        "youngs_modulus": (40.0, 90.0),
        "linear_density": (9.0, 10.0),
        "layouts": {"slack": 0.6, "coil": 0.3, "straight": 0.1},
        "ends": {"a": {"fc_plug": 1.0}, "b": {"fc_plug": 1.0}},
    },
    "fiber_lc": {
        "category": "Fibre optics",
        "label": "Fibre patch cord, simplex Ø2 mm, LC/PC",
        "profile": ("round", 2.0),
        "bend": 30.0,
        "conductors": ["#f2f0ea"],  # the 900 µm tight buffer
        "jacket": "lszh",
        "colors": ["#e8c62c", "#e07b2a", "#3fb8c9"],
        "lengths": {1.0: 0.4, 2.0: 0.35, 3.0: 0.25},
        "tolerance": 0.01,
        "youngs_modulus": (40.0, 90.0),
        "linear_density": (3.6, 4.4),
        "layouts": {"slack": 0.6, "coil": 0.3, "straight": 0.1},
        "ends": {"a": {"lc_plug": 1.0}, "b": {"lc_plug": 1.0}},
    },
    "fiber_sc": {
        "category": "Fibre optics",
        "label": "Fibre patch cord, simplex Ø3 mm, SC/PC",
        "profile": ("round", 3.0),
        "bend": 30.0,
        "conductors": ["#f2f0ea"],  # the 900 µm tight buffer
        "jacket": "lszh",
        "colors": ["#e8c62c", "#e07b2a", "#3fb8c9"],
        "lengths": {1.0: 0.4, 2.0: 0.35, 3.0: 0.25},
        "tolerance": 0.01,
        "youngs_modulus": (40.0, 90.0),
        "linear_density": (9.0, 10.0),
        "layouts": {"slack": 0.6, "coil": 0.3, "straight": 0.1},
        "ends": {"a": {"sc_plug": 1.0}, "b": {"sc_plug": 1.0}},
    },
    "fiber_st": {
        "category": "Fibre optics",
        "label": "Fibre patch cord, simplex Ø3 mm, ST/PC",
        "profile": ("round", 3.0),
        "bend": 30.0,
        "conductors": ["#f2f0ea"],  # the 900 µm tight buffer
        "jacket": "lszh",
        "colors": ["#e8c62c", "#e07b2a", "#3fb8c9"],
        "lengths": {1.0: 0.4, 2.0: 0.35, 3.0: 0.25},
        "tolerance": 0.01,
        "youngs_modulus": (40.0, 90.0),
        "linear_density": (9.0, 10.0),
        "layouts": {"slack": 0.6, "coil": 0.3, "straight": 0.1},
        "ends": {"a": {"st_plug": 1.0}, "b": {"st_plug": 1.0}},
    },
}


def end_connector(variant: str) -> tuple[str | None, str]:
    """('usb_c', 'plug') for 'usb_c_plug', (None, 'cut') for 'cut'."""
    for role in ("plug", "inline"):
        if variant.endswith("_" + role):
            return variant[: -len(role) - 1], role
    return None, variant


def connectors_of(preset: dict) -> list[str]:
    """Connector families used by a preset's ends, in order of appearance."""
    out = []
    for end in ("a", "b"):
        for variant in preset["ends"][end]:
            key, _ = end_connector(variant)
            if key and key not in out:
                out.append(key)
    return out
