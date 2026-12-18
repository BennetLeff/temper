# Compare U4's nine positive polygon flashes by exact coordinate and full macro
# text. Keep every other command, including the three tool definitions, in order.
/^%AMFreePoly[012][*]$/ {
    tool=46+substr($0,12,1)
    if (tool in polygon || getline != 1 || $0 !~ /^4,1,/) bad=1
    polygon[tool]=$0
    next
}
/^%ADD4[678]FreePoly/ {
    if ($0 != ("%ADD" (46+defs) "FreePoly" (defs+0) ",0.000000*%")) bad=1
    defs++
}
/^D4[678][*]$/ {tool=substr($0,2,2)+0;active=1;next}
active && $0=="%TO.C,U4*%" {print;next}
active {
    if ($0 !~ /^X[0-9]+Y-[0-9]+D03[*]$/ || !(tool in polygon) || seen[$0]++) bad=1
    flash[++n]=$0 " " polygon[tool]
    active=0
    next
}
{print}
END {
    if (bad || active || n!=9 || defs!=3) exit 1
    for (i=1;i<=n;i++) {
        for(j=i+1;j<=n;j++) if (flash[j]<flash[i]) {
            swap=flash[i]; flash[i]=flash[j]; flash[j]=swap
        }
        print flash[i]
    }
}
