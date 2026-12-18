# Link every U308 at-risk drill to its native center through U309. Keep U306
# geometry order inside each group. The first 16 targets get priority.
BEGIN{OFS="\t"}
FILENAME==ARGV[1]{
    if($10==1){
        if(($1,$2) in targets || $3!="-" || $4!="F")exit 1
        targets[$1,$2]=$5
        priority[$1,$2]=$9
        k++
    }
    next
}
FILENAME==ARGV[2]{
    if(($1,$2) in targets){
        if(($1,$2) in pads)exit 1
        pads[$1,$2]=$5
        nets[$1,$2]=$3
        if($3!=$6 || index($5,targets[$1,$2]".")!=1 || $7!=(priority[$1,$2]?50:100))exit 1
        m++
    }
    next
}
$1=="hole"{
    x=int(($3+500)/1000)*1000
    y=int(($4+500)/1000)*1000
    if((x,y) in targets){
        if($2!=nets[x,y] || seen[x,y]++ || $3%1000==500 || $4%1000==500)exit 1
        row=$3 OFS $4 OFS "F" OFS pads[x,y] OFS 0
        if(priority[x,y])print row
        else later[++defer]=row
        n++
    }
}
END{
    if(n!=219||k!=219||m!=219||defer!=203)exit 1
    for(i=1;i<=defer;i++)print later[i]
}
