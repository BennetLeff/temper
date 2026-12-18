BEGIN{OFS="\t"}
NR==FNR{
    x[$2,$3,$4]=$5;y[$2,$3,$4]=$6;n++
    next
}
{
   for (i=3;i<=5;i+=2) {
       if (($1,$i,$(i+1)) in x) {
           if($9!=0)exit 1
           k=$1 SUBSEP $i SUBSEP $(i+1)
           $i=x[k];$(i+1)=y[k];m++
       }
   }
   print
}
END{if(m!=4*n)exit 1}
