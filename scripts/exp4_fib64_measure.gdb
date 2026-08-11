set pagination off
file bin/fib64
break fib if n == 1
run 4
bt
frame 0
printf "FIB frame0\n"
p/x $rbp
p/x $rsp
x/gx $rbp+8
frame 1
printf "FIB frame1\n"
p/x $rbp
p/x $rsp
x/gx $rbp+8
frame 2
printf "FIB frame2\n"
p/x $rbp
p/x $rsp
x/gx $rbp+8
