.DEFAULT_GOAL := all
PASMO ?= $(CURDIR)/build/pasmo/pasmo
export PASMO
X128 ?= x128
export X128
Z64K_JAR ?= build/Z64K.jar
PRIVATE_ROM64 ?= private-roms/C128-kernal-mine-64k.BIN
VERSION ?= 0.1.0

.PHONY: all tools public private release verify test test-runtime test-z64k benchmark benchmark-z64k test-private help clean
all: public private
help:
	@echo 'make              Build every public 16/32 KiB ROM and private 64 KiB if present'
	@echo 'make release      Package only public ROMs, hashes, provenance and release notes (VERSION=0.1.0)'
	@echo 'make verify       Reassemble original CXROM with MAC and verify every ROM boundary'
	@echo 'make test         Test every public ROM with stock CP/M, FastCPM and ZPM under VICE'
	@echo 'make benchmark    Compare original/optimized ROM on the same CP/M workloads'
	@echo 'make test-private Test both private 64 KiB banks against all OS fixtures'
	@echo 'make benchmark-z64k Z64K_JAR=path  Original/optimized VDC timing comparisons'
	@echo 'make test-runtime Detailed VICE insert/scroll/fill and historical GCR experiments'
	@echo 'make test-z64k Z64K_JAR=path  VDC correctness/timing, 16/64 KiB and short-fill repair'
	@echo 'PASMO, X128, Z64K_JAR and PRIVATE_ROM64 override tool/input locations'
	@echo 'make clean        Remove generated build files (private inputs are retained)'
tools: build/pasmo/pasmo build/RunCPM build/ctools/ctools
build/pasmo/pasmo: $(wildcard tools/vendor/pasmo/*.cpp tools/vendor/pasmo/*.h)
	@mkdir -p build/pasmo
	cp -R tools/vendor/pasmo/. build/pasmo/
	cd build/pasmo && ./configure --quiet
	$(MAKE) -C build/pasmo pasmo
build/RunCPM: $(wildcard tools/runcpm/*)
	@mkdir -p build
	$(CC) -std=gnu99 -O2 tools/runcpm/main.c -lncurses -o $@
build/ctools/ctools: $(wildcard tools/ctools/*)
	@mkdir -p build/ctools
	cp tools/ctools/* build/ctools/
	$(MAKE) -C build/ctools -f makefile.unx ctools cformat
public: tools
	python3 -B tools/build_roms.py
private: public
	python3 -B tools/build_roms.py --private "$(PRIVATE_ROM64)"
release: public
	python3 -B tools/release.py --version "$(VERSION)"
verify: public
	python3 -B tools/verify_cxrom.py
	python3 -B tools/build_roms.py --verify
build/standard.d71: assets/disks/fastcpm.d71
	@mkdir -p build
	cp $< $@
test: public build/standard.d71
	python3 -B tests/compatibility.py
test-private: private
	python3 -B tests/compatibility.py --private
benchmark: public
	python3 -B tests/compatibility.py --benchmark
test-runtime: public build/standard.d71
	python3 -B tests/rom_runtime.py
test-z64k: public build/standard.d71
	python3 -B tests/z64k/vdc.py "$(Z64K_JAR)" --vdc-kib 16 --output build/vdc-optimized-16
	python3 -B tests/z64k/vdc.py "$(Z64K_JAR)" --vdc-kib 64 --output build/vdc-optimized-64
	python3 -B tests/z64k/vdc.py "$(Z64K_JAR)" --short-fill
benchmark-z64k: test-z64k
	python3 -B tests/z64k/vdc.py "$(Z64K_JAR)" --original --rom assets/roms/kernal.318020-05.bin --vdc-kib 16 --output build/vdc-original-16
	python3 -B tests/z64k/vdc.py "$(Z64K_JAR)" --original --rom assets/roms/kernal.318020-05.bin --vdc-kib 64 --output build/vdc-original-64
clean:
	python3 -c 'import shutil; shutil.rmtree("build", ignore_errors=True)'
