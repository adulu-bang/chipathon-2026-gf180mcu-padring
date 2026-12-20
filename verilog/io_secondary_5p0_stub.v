(* blackbox *)
module io_secondary_5p0 (
`ifdef USE_POWER_PINS
    inout wire VDD,
    inout wire VSS,
`endif
    inout wire ASIG5V,
    inout wire to_gate
);
endmodule
