import json, shapely
from shapely.geometry import Polygon
from shapely.ops import unary_union
LAYERS = ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"]
TH = [0.070, 0.061, 0.061, 0.070]          # mm, from the board stackup block
def load(p):
    return json.load(open(p))
def layer_union(G, net, li):
    return unary_union([Polygon(o, h).buffer(0) for o, h in G["nets"][net]["poly"][li]])
