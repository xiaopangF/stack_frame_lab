set pagination off
file bin/alignment64
break *abi_probe
run probe
printf "ABI raw entry\n"
p/x $rsp
p/x ((unsigned long)$rsp) & 0xf
si
printf "after first instruction\n"
p/x $rsp
p/x ((unsigned long)$rsp) & 0xf
