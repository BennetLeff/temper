# The preceding edit centers the offset row. Preserve UUIDs and layers.
# All nine apertures have 940 x 810 um centers. Only internal edges extend.
function outline(top,bottom,    p) {
    p = "(xy -0.47 -0.405)"
    if (top) p = "(xy -0.47 -0.495) (xy -0.4 -0.495) (xy -0.135 -0.405) (xy 0.135 -0.405) (xy 0.4 -0.495)"
    p = p (top ? " (xy 0.47 -0.495)" : " (xy 0.47 -0.405)")
    if (bottom) p = p " (xy 0.47 0.495) (xy 0.4 0.495) (xy 0.135 0.405) (xy -0.135 0.405) (xy -0.4 0.495) (xy -0.47 0.495)"
    else p = p " (xy 0.47 0.405) (xy -0.47 0.405)"
    if (ENVIRON["profile"]=="equal") {
        gsub(/0[.]4 /, top && bottom ? "0.41 " : "0.305 ",p)
        gsub(/0[.]135 /, top && bottom ? "0.26 " : "0.095 ",p)
    }
    return "(primitives (gr_poly (pts " p ") (width 0) (fill yes)))"
}
/\(pad "" smd rect$/ {
    if (!sub(/smd rect/,"smd custom")) exit 1
    print
    if (getline != 1 || $1!="(at") exit 1
    y=$3
    print
    if (getline != 1 || !sub(/size 0.96 0.84375/,"size 0.2 0.2")) exit 1
    print
    if (getline != 1 || $2!="\"F.Paste\")") exit 1
    print
    print "(options (clearance outline) (anchor rect))"
    print outline(y!="-2.09)",y!="0.71)")
    n++
    next
}
{print}
END{if(n!=9)exit 1}
