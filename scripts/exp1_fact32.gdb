set pagination off
set disassemble-next-line on

file bin/fact32
break fact
run 3

define dump_fact32
  printf "\n--- fact frame ---\n"
  info frame
  printf "esp = "
  p/x $esp
  printf "ebp = "
  p/x $ebp
  printf "arg n [ebp+8] = "
  x/wd $ebp+8
  printf "return address [ebp+4] = "
  x/xw $ebp+4
  printf "saved caller ebp [ebp] = "
  x/xw $ebp
  printf "stack top words from esp:\n"
  x/12xw $esp
end

dump_fact32
