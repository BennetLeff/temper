        # After centering, the current record is the pad (at X Y).
        # The pinned U4 is on top at (208, 50.1), with zero rotation.
        x = sprintf("%.0f", ($2 + 208) * 1000000)
        y = sprintf("%.0f", ($3 + 50.1) * 1000000)
        key = x SUBSEP y
        if (pads == 0) {
            grid = ENVIRON["here"] "/../windowmargin/grid.tsv"
            if ((getline line < grid) != 1) exit 1
            while ((getline line < grid) == 1) {
                if (split(line, item, "\t") != 7) exit 1
                k = item[1] SUBSEP item[2]
                if (k in widths) exit 1
                widths[k] = item[3]
                heights[k] = item[4]
                rows++
            }
            if (rows != 9) exit 1
            close(grid)
        }
        if (!(key in widths)) exit 1
        w = sprintf("%.3f", widths[key] / 1000)
        h = sprintf("%.3f", heights[key] / 1000)
        delete widths[key]
