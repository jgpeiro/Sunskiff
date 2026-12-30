"""
palette.py - colour script of Sunskiff: a coastal city at golden hour.

Material indices 0..95 are six ship liveries of 16 colours (chosen per draw
call with the material offset). Everything from 96 on is shared by the world,
the effects and the HUD. Sky and light settings are exported to the firmware.
"""
from meshlib import Materials, OPAQUE, ALPHA, ADD, UNLIT, TWOSIDE, NOFOG, DECAL, NOZ

GLOW = UNLIT | NOFOG

LIVERY_SLOTS = ["hull", "hull2", "second", "accent", "dark", "glass", "ring", "core",
                "trim", "jet", "jetcore", "trail", "belly", "badge"]
LIVERIES = [  # invented teams: hull, hull2, second, accent, jet, trail
    ("Tern",     0xF4EBDD, 0xDCCFC0, 0xE4573D, 0x1E5A60, 0xFF8A50, 0xFFB070),
    ("Okapi",    0x5B3A6E, 0x452A58, 0xF2A65A, 0xF7E3C4, 0xE070FF, 0xC880FF),
    ("Juniper",  0x2F7F6B, 0x23614F, 0xF3D9A4, 0xE4573D, 0x60FFC0, 0x80FFD0),
    ("Saffron",  0xF0A92E, 0xCF861B, 0x3B2B45, 0xFFF1D0, 0xFFD060, 0xFFE090),
    ("Cobalt",   0x4A6FB5, 0x37548E, 0xF7D6C0, 0xE86A8A, 0x70A8FF, 0x90C0FF),
    ("Madder",   0xB23A4C, 0x8A2A3C, 0xE9D7D0, 0x33303F, 0xFF6078, 0xFF90A0),
]

WORLD = {
    # circuit
    "road1": 0x5C5366, "road2": 0x4A4256, "road3": 0x6E6272, "road4": 0x3C3548, "road5": 0x82707F,
    "wall1": 0xCDB9AE, "wall2": 0xB49C98, "wall3": 0x8C7584, "walltop": 0xE8D8C6,
    "deck1": 0x6B5870, "deck2": 0x574760,
    "crimson": 0xC94A3F, "teal": 0x2C7D7E, "navy": 0x2A2E4A, "cream": 0xF6E9D2, "ochre": 0xE0A040,
    # city
    "tow1": 0xE9C9A8, "tow2": 0xD69A78, "tow3": 0xB8705F, "tow4": 0x87506A, "tow5": 0x5D4468,
    "tow6": 0x3F7F86, "tow7": 0x2F6270, "tow8": 0xF3E2C6, "tow9": 0x9CB7AE, "plinth": 0x6F5A6C,
    "garden": 0x5E8A5A, "garden2": 0x47704F,
}
CROWD = [0xE86A50, 0xF2C15A, 0x4FA39A, 0xF4E4CC, 0x7D5BA0, 0x3C4468]
UNLIT_WORLD = {
    "amber": (0xFFC060, 0), "mint": (0x8CF5D0, 0), "window": (0xFFDC96, 0), "windowc": (0xBFF0E8, 0),
    "white": (0xFFFFFF, 0), "lampred": (0xFF6A5A, 0),
}
FX = {
    "line": (0xF2E6D4, OPAQUE | DECAL, 255), "shadow": (0x1A1030, ALPHA | UNLIT | DECAL | TWOSIDE, 120),
    "shipshadow": (0x140C28, ALPHA | UNLIT | DECAL | TWOSIDE, 170),
    "amberglow": (0xFF9A40, ADD | UNLIT | TWOSIDE, 90), "mintglow": (0x50E0B0, ADD | UNLIT | TWOSIDE, 80),
    "boost": (0x7CFFD8, OPAQUE | UNLIT | DECAL, 255), "boostglow": (0x40D0A0, ADD | UNLIT | DECAL | TWOSIDE, 120),
    "streak": (0xFFE2B8, ADD | UNLIT | TWOSIDE, 110), "spark": (0xFFD080, ADD | UNLIT | TWOSIDE, 255),
    "glint": (0xFFE8C0, ALPHA | UNLIT | DECAL | TWOSIDE, 70),
}
SKYMAT = {  # drawn behind everything
    "sun": (0xFFF6DC, 255, ALPHA), "sunglow": (0xFFB060, 150, ADD), "sunhalo": (0xFF7A4A, 110, ADD),
    "cloud1": (0xFFD9B0, 235, ALPHA), "cloud2": (0xF2A98C, 225, ALPHA), "cloud3": (0xB77C94, 215, ALPHA),
    "moon1": (0xE8D3D6, 190, ALPHA), "moon2": (0xC9AEC4, 190, ALPHA), "moonring": (0xF6DEC8, 150, ALPHA),
    "far1": (0xD98C78, 255, ALPHA), "far2": (0xB9707A, 255, ALPHA), "far3": (0xE8A483, 255, ALPHA),
    "isle": (0x8E5F78, 255, ALPHA), "glitter": (0xFFE0A0, 200, ADD),
}
HUDMAT = {  # drawn in front of everything
    "h_panel": (0x1C1430, 150), "h_text": (0xFFF6E6, 255), "h_dim": (0xCDB9C6, 255),
    "h_hot": (0xFF7A4A, 255), "h_mint": (0x8CF5D0, 255), "h_track": (0xFFF0DC, 230),
    "h_edge": (0xFFC060, 255), "h_shadow": (0x1C1430, 170),
}

# sky gradient: (position 0 = zenith .. 63 = far below the horizon, colour)
HORIZON = 44
SKY_STOPS = [(0, 0x1F3F66), (14, 0x3E6E8E), (26, 0x8FA9A8), (34, 0xE9C08E), (40, 0xF9A26C),
             (43, 0xFBC48C), (44, 0xFFD9A6), (44.6, 0xC78A7C), (47, 0x8A6A7C), (54, 0x3F5A72), (63, 0x24405A)]
FOG = 0xEBAA86
SUN_DIR = (-0.62, 0.34, 0.70)
AMBIENT = 0x5A5474          # 0x80 = 1.0 : violet shadows
SUN = 0x86704E              # warm key light


def materials():
    m = Materials()
    for t, (_, hull, hull2, second, accent, jet, trail) in enumerate(LIVERIES):
        cols = [(hull, 0, 255), (hull2, 0, 255), (second, 0, 255), (accent, 0, 255), (0x2B2636, 0, 255),
                (0x24404E, 0, 255), (jet, UNLIT, 255), (0xFFFFFF, UNLIT, 255), (0xFFFFFF, 0, 255),
                (jet, ADD | UNLIT | TWOSIDE, 170), (0xFFFFFF, ADD | UNLIT | TWOSIDE, 220),
                (trail, ADD | UNLIT | TWOSIDE, 150), (0x4A4254, 0, 255), (accent, 0, 255)]
        for i, (rgb, fl, al) in enumerate(cols):
            m.put(t * 16 + i, f"ship{t}_{LIVERY_SLOTS[i]}", rgb, fl, al)
    i = 96
    for n, rgb in WORLD.items():
        m.put(i, n, rgb); i += 1
    for k, rgb in enumerate(CROWD):
        m.put(i, f"crowd{k}", rgb); i += 1
    for n, (rgb, fl) in UNLIT_WORLD.items():
        m.put(i, n, rgb, UNLIT | fl); i += 1
    for n, (rgb, fl, al) in FX.items():
        m.put(i, n, rgb, fl, al); i += 1
    for n, (rgb, al, bl) in SKYMAT.items():
        m.put(i, n, rgb, bl | GLOW | TWOSIDE | NOZ, al); i += 1
    for n, (rgb, al) in HUDMAT.items():
        m.put(i, n, rgb, ALPHA | GLOW | TWOSIDE | NOZ, al); i += 1
    for k in range(20):                       # speed arc segments, recoloured by hud.c
        m.put(i, f"h_arc{k}", 0xFFFFFF, ALPHA | GLOW | TWOSIDE | NOZ, 200); i += 1
    for k in range(6):                        # map markers
        m.put(i, f"h_mark{k}", LIVERIES[k][1] if k else 0xFFFFFF, ALPHA | GLOW | TWOSIDE | NOZ, 255); i += 1
    assert i <= 256, i
    return m


def sky_table():
    out = []
    for i in range(64):
        for (p0, c0), (p1, c1) in zip(SKY_STOPS, SKY_STOPS[1:]):
            if p0 <= i <= p1:
                f = (i - p0) / (p1 - p0)
                ch = [int(round(((c0 >> s) & 255) * (1 - f) + ((c1 >> s) & 255) * f)) for s in (16, 8, 0)]
                out.append(ch[0] << 16 | ch[1] << 8 | ch[2])
                break
    return out
