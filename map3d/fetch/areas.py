"""The areas of the 3D map. Boxes are UTM 20N meters: west, south, east, north. photo/ground/trees are meters per pixel."""
AREAS = {
    'deshaies': dict(box=(626800, 1801400, 631800, 1808200), photo=1.0, ground=2.5, trees=1.0),
    'kahouanne': dict(box=(629000, 1808400, 632600, 1812200), photo=0.6, ground=2.0, trees=1.0),
    'petiteterre': dict(box=(699400, 1787200, 703500, 1790400), photo=0.8, ground=2.0, trees=1.0),
    'saintes': dict(box=(641000, 1750000, 655200, 1757200), photo=2.0, ground=5.0, trees=2.0),
    'mariegalante': dict(box=(677800, 1753800, 694800, 1771800), photo=4.0, ground=10.0, trees=4.0),
    'desirade': dict(box=(702300, 1801000, 715800, 1810000), photo=2.5, ground=5.0, trees=2.5),
    'soufriere': dict(box=(638800, 1770400, 646600, 1778200), photo=2.0, ground=4.0, trees=2.0),
    'basseterre': dict(box=(625800, 1761800, 656800, 1812400), photo=8.0, ground=20.0, trees=8.0),
    'all': dict(box=(614000, 1744000, 720000, 1832000), photo=16.0, ground=40.0, trees=None),
}
