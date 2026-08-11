set pagination off
set disassemble-next-line on

file bin/alignment64
break abi_probe
break sse_vulnerable
break sse_force_aligned

run probe

define dump_rsp64
  printf "\n--- rsp alignment ---\n"
  p/x $rsp
  p/x $rsp & 0xf
  info frame
  x/8gx $rsp
end

dump_rsp64

printf "\nUse these commands next:\n"
printf "  run normal\n"
printf "  run misalign\n"
printf "  run force\n"
printf "  disassemble /r sse_vulnerable\n"
printf "  disassemble /r sse_force_aligned\n"
