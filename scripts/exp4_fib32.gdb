set pagination off
set disassemble-next-line on

file bin/fib32
break fib if n == 1
run 4

bt full

define dump_fib32
  printf "\n--- selected fib frame ---\n"
  info frame
  printf "esp = "
  p/x $esp
  printf "ebp = "
  p/x $ebp
  printf "n [ebp+8] = "
  x/wd $ebp+8
  printf "return address [ebp+4] = "
  x/xw $ebp+4
  printf "saved caller ebp [ebp] = "
  x/xw $ebp
  printf "locals / saved registers near ebp:\n"
  x/12xw $ebp-32
end

dump_fib32

printf "\nUse 'frame N' then 'dump_fib32' to inspect each activation record.\n"
