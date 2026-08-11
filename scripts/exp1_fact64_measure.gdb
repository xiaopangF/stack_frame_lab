set pagination off
file bin/fact64
break fact
run 3
printf "FACT stop1\n"
p/x $rbp
p/x $rsp
x/gx $rbp+8
continue
printf "FACT stop2\n"
p/x $rbp
p/x $rsp
x/gx $rbp+8
continue
printf "FACT stop3\n"
p/x $rbp
p/x $rsp
x/gx $rbp+8
bt
