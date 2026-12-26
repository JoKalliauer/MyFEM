# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-26

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-26 11:35 CET: Claude Opus 5.6: Names the input columns of STIFF

"""Layout of the ``.xlsx`` input files of STIFF 2D (TU Munich).

STIFF imports and exports these files itself. It finds a column by the names above it, so
the names have to be the same. The layout was learned from files that STIFF reads and
from the results that it calculates for them. Nothing of STIFF is contained here.

Units are free in STIFF; MyFEM uses kN, m, K, and degrees. x points to the right, z down.
"""

NODES, ELEMENTS, STEPS, SETUP = "Knoten", "System", "L-V", "SetUp"
FIRST_NODE, FIRST_ELEMENT = 3, 4  # rows
MOST_ITEMS = 40  # nodes, and elements, in the sheets of STIFF
THEORY = ("B", 11)  # in the sheet SetUp

# Column, title of its group, and name
NODE_COLUMNS = {
    "number": ("B", "", "Knoten"),
    "x": ("C", "Koordinaten", "x"),
    "z": ("D", "", "z"),
    # 0 is restrained; equal numbers move together.
    "u": ("E", "Freiheitsgrad\nNummer", "u"),
    "w": ("F", "", "w"),
    "phi": ("G", "", "phi"),
    "Px": ("H", "Knotenlasten", "Px"),
    "Pz": ("I", "", "Pz"),
    "My": ("J", "", "My"),
    "ku": ("Q", "Federhärte", "k_u"),
    "kw": ("R", "", "k_w"),
    "kphi": ("S", "", "k_phi"),
    "angle": ("W", "Knoten-\nverdrehung", "θ"),
    "Mpl": ("X", "plast.\nMoment", "Mpl"),
    # Given displacements, added to those of the numbers above
    "u0": ("AB", "Vorverformung", "u0"),
    "w0": ("AC", "", "w0"),
    "phi0": ("AD", "", "j0"),
}
_NODE_RESULTS = {
    "K": ("Verschiebung", "u"),
    "L": ("", "w"),
    "M": ("", "phi"),
    "N": ("Auflagerkräfte", "A x"),
    "O": ("", "Az"),
    "P": ("", "My"),
    "T": ("Federkräfte", "A x"),
    "U": ("", "Az"),
    "V": ("", "My"),
    "Y": ("plast.\nVerdrehung", "j_pl"),
    "Z": ("Versatz", "x0"),
    "AA": ("", "z0"),
    "AE": ("Einflusslinie", "Wert"),
}
# Column, title of its group, title of its smaller group, and name
ELEMENT_COLUMNS = {
    "number": ("B", "", "", "Element"),
    "a": ("C", "", "Knotennummer", "a"),
    "b": ("D", "", "", "b"),
    "length": ("E", "Geometrie", "Länge", "L"),
    "angle": ("F", "", "Winkel", "alpha"),
    # A negative stiffness is rigid.
    "EI": ("G", "", "Steifigkeiten", "EI"),
    "EA": ("H", "", "", "EA"),
    "GAs": ("I", "", "", "GAs"),
    "ends": ("J", "", "", "GE"),
    "theory": ("K", "", "", "Theorie"),
    # Constant loads per length, local and global
    "qx": ("L", "konstante Linienlasten", "lokal", "qx"),
    "qz": ("M", "", "", "qz"),
    "gx": ("N", "", "global", "qx"),
    "gz": ("O", "", "", "qz"),
    # Linear loads, at the start and at the end
    "qx1": ("P", "lineare Linienlasten", "lokal", "qxi"),
    "qx2": ("Q", "", "", "qxk"),
    "qz1": ("R", "", "", "qzi"),
    "qz2": ("S", "", "", "qzk"),
    "gx1": ("T", "", "global", "qxi"),
    "gx2": ("U", "", "", "qxk"),
    "gz1": ("V", "", "", "qzi"),
    "gz2": ("W", "", "", "qzk"),
    "tendon": ("X", "Vorspannung", "Spannkraft", "P"),
    "tendon1": ("Y", "", "Abstände am Rand", "e1"),
    "tendon2": ("Z", "", "", "e2"),
    "tendon_sag": ("AA", "", "Seilstich", "f"),
    # Temperature: lower minus upper side, uniform, coefficient, and height
    "dT": ("AB", "Temperaturlasten", "deltaT", "Tu -To"),
    "T": ("AC", "", "T const.", "T ||"),
    "alpha": ("AD", "", "alphaT", "αT"),
    "height": ("AE", "", "Höhe", "h"),
    "bow": ("AF", "Theorie II. Ordnung", "Vorverkrümmung", "w0"),
    "sway": ("AG", "", "Schrägstellung", "psi0"),
    # Down along the beam, down along the horizontal, and across the beam
    "dead": ("AM", "Tragwerkslasten", "ständig", "Eigengewicht"),
    "snow": ("AN", "", "veränderlich", "Schnee"),
    "wind": ("AO", "", "", "Wind"),
    "bedding": ("AP", "elast. Bettung", "Bettungsziffer", "k"),
    "Mpl": ("AR", "Fließgelenk", "plast. Moment", "Mpl"),
}
_ELEMENT_OTHERS = {
    "AH": ("", "Stablängs", "S"),
    "AI": ("", "kraft", "S geschätzt"),
    "AJ": ("", "", "dx"),
    "AK": ("", "ThIIIO", "dy"),
    "AL": ("", "", "psi"),
    "AQ": ("", "Einflusslinie", "Lastgurt"),
    "AS": ("", "Sensitivität", "Response"),
    "AT": ("", "", "Parameter"),
    "AU": ("Element", "gesplittet", "ja/nein"),
}
# Values of "theory"; 0 is that of the whole model.
FIRST_ORDER, SECOND_ORDER, THIRD_ORDER, BEDDED, SHEAR = 1, 2, 3, 4, 5
# Hinges at the start and the end of an element
ENDS = {(False, False): 1, (True, False): "2a", (False, True): "2b", (True, True): 3}

# Names in the first columns of the other sheets, and the values of a new model
STEP_NAMES = {
    "A": "Lastschritt",
    "B": "Verschiebung",
    "C": "Lastfaktor",
    "D": "FG",
    "E": "Last-Verschiebungs-Diagramm",
}
SETUP_VALUES: tuple[tuple[str, float | str | None], ...] = (
    ("Vorlesung", "Standard"),
    ("Abmessungen", None),
    ("Xmin", None),
    ("Xmax", None),
    ("Zmin", None),
    ("Zmax", None),
    ("Rastereinteilung", None),
    ("Dx", 1),
    ("Dz", 1),
    ("Einstellungen", None),
    ("Theorie", FIRST_ORDER),
    ("Traglast", 0),
    ("ThIIO_Acc", 1e-5),
    ("ThIIO_Maxit", 100),
    ("ThIIO_EW_Acc", 1e-5),
    ("ThIIO_EW_Maxit", 100),
    # Offsets and scales of the drawing; STIFF needs any before it draws the first time.
    ("Abbildung", None),
    ("Ax", 10),
    ("Bx", 1.5),
    ("Az", -20),
    ("Bz", 1.5),
    ("Internes", None),
    ("Lager", 1),
    ("dopp. Lager", 0),
    ("Lagerkräfte zeigen", 0),
    ("Lasten", 1),
    ("gestr. Faser", 1),
    ("Mpl zeigen", 0),
    ("IdForce", 0),
    ("StdKnoten", 1),
    ("StdElement", 1),
    ("DispSclFac", 1),
    ("Sensitivity", 0),
    ("Einflusslinie", 0),
    ("Projekt", None),
    ("GraphTextScale", 1),
    ("BackgroundPicture", None),
    ("GUI Input Device", "Maus"),
    ("GUI Fangradius", 0.5),
)


def titles() -> dict[str, dict[tuple[str, int], str]]:
    """Return the names above the columns of the sheets for nodes and elements."""
    nodes = {column: names for column, *names in NODE_COLUMNS.values()}
    elements = {column: names for column, *names in ELEMENT_COLUMNS.values()}
    return {
        sheet: {
            (column, row): name
            for column, names in columns.items()
            for row, name in enumerate(names, 1)
            if name
        }
        for sheet, columns in (
            (NODES, nodes | _NODE_RESULTS),
            (ELEMENTS, elements | _ELEMENT_OTHERS),
        )
    }
