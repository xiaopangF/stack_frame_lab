CC ?= gcc
BIN := bin

WARN := -Wall -Wextra -Wpedantic
DEBUG := -g -O0 -fno-omit-frame-pointer -fno-inline -fno-optimize-sibling-calls
NOPIE := -no-pie

.PHONY: all all32 clean exp1-32 exp1-64 exp2-64 exp3-64 exp4-32 exp4-64

all: exp1-64 exp2-64 exp3-64 exp4-64

all32: exp1-32 exp4-32

$(BIN):
	mkdir -p $(BIN)

exp1-32: $(BIN)/fact32
exp1-64: $(BIN)/fact64
exp2-64: $(BIN)/dfs_overflow64
exp3-64: $(BIN)/alignment64
exp4-32: $(BIN)/fib32
exp4-64: $(BIN)/fib64

$(BIN)/fact32: experiments/exp1_factorial/src/fact.c | $(BIN)
	$(CC) $(WARN) $(DEBUG) $(NOPIE) -m32 $< -o $@

$(BIN)/fact64: experiments/exp1_factorial/src/fact.c | $(BIN)
	$(CC) $(WARN) $(DEBUG) $(NOPIE) -m64 $< -o $@

$(BIN)/dfs_overflow64: experiments/exp2_dfs_overflow/src/dfs_overflow.c | $(BIN)
	$(CC) $(WARN) $(DEBUG) $(NOPIE) -m64 $< -o $@

$(BIN)/alignment64: experiments/exp3_alignment/src/alignment.c | $(BIN)
	$(CC) $(WARN) $(DEBUG) $(NOPIE) -m64 -msse2 -mno-stackrealign $< -o $@

$(BIN)/fib32: experiments/exp4_fibonacci/src/fib.c | $(BIN)
	$(CC) $(WARN) $(DEBUG) $(NOPIE) -m32 $< -o $@

$(BIN)/fib64: experiments/exp4_fibonacci/src/fib.c | $(BIN)
	$(CC) $(WARN) $(DEBUG) $(NOPIE) -m64 $< -o $@

clean:
	rm -rf $(BIN)/*
