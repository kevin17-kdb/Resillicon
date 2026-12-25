.PHONY: demo verify formal map report check route
demo:
	mkdir -p build
	PYTHONPATH=verification python3 -c 'from programs import work; print("\n".join("%08x"%x for x in work+[0]*(256-len(work))))' >build/program.hex
	iverilog -g2012 -s tb -o build/t15 rtl/*.v verification/tb.sv
	vvp build/t15 +trace +wave $(FAULT)
FAULT ?= +mask=1
verify:
	mkdir -p build
	python3 verification/run.py
	python3 report.py
formal:
	mkdir -p build
	python3 verification/prove.py >build/formal.txt
	cp build/formal.txt results/formal.txt
	cat results/formal.txt
map:
	mkdir -p build
	python3 physical/map.py
	python3 report.py
report:
	python3 report.py
check:
	sha256sum -c SHA256SUMS
route:
	test -n "$(FLOW_HOME)"
	$(MAKE) -C "$(FLOW_HOME)" DESIGN_CONFIG=$(CURDIR)/physical/config.mk
