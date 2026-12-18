# Run in the U141 STEP reader, using its loaded trial solids and board axes.
# The alternate moves only C42 another 0.070 mm right. Positive board Y is -STEP Y.
def opposing_gaps(model, move, distance, translate_body):
    j3 = model["J3"]
    with open("diagonal.raw", "x") as output:
        for dx in (0.0, 0.070):
            cap = translate_body(model["C42"], dx, 0)
            nominal = distance(cap, j3)
            vertical = distance(translate_body(cap, 0, 0.100), translate_body(j3, 0, -0.100))
            diagonal = distance(translate_body(cap, *move), translate_body(j3, -move[0], -move[1]))
            print(dx, *move, nominal, vertical, diagonal, distance(cap, model["J10"]), file=output)


opposing_gaps(candidate, (0.060, 0.080), gap, translate)  # noqa: F821
