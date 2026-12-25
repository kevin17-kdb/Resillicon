export DESIGN_NAME = core
export PLATFORM = nangate45
RS_ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/..)
export VERILOG_FILES = $(RS_ROOT)/rtl/protection.v $(RS_ROOT)/rtl/core.v
export SDC_FILE = $(RS_ROOT)/physical/core.sdc
export CORE_UTILIZATION = 35
export PLACE_DENSITY = 0.50
export SYNTH_HIERARCHICAL = 1
