module A53_trng_top (
    `ifdef USE_POWER_PINS
        inout  wire VDD,
        inout  wire GND,
    `endif
    input  wire clk,
    input  wire rst_n,
    input  wire test_mode_en,
    input  wire test_data_in,
    inout  wire vin_vco,
    inout  wire analog_raw_out,
    output wire data_serial_out,
    output wire bist_flag_out
);

    // Internal inter-block wires (protected side of secondary ESD)
    (* keep = "true" *) wire vin_vco_core;
    (* keep = "true" *) wire raw_trng_sig;
    wire apt_pass_w;
    wire rct_pass_w;
    wire uart_busy_w;
    wire trng_out;

    assign bist_flag_out   = apt_pass_w & rct_pass_w;
    assign data_serial_out = test_mode_en ? test_data_in : trng_out;

    // Secondary ESD on vin_vco (pad -> ring oscillator VinVCO)
    io_secondary_5p0 u_esd_vin_vco (
        `ifdef USE_POWER_PINS
        .VDD(VDD),
        .VSS(GND),
        `endif
        .ASIG5V(vin_vco),
        .to_gate(vin_vco_core)
    );

    // Secondary ESD on analog_raw_out (pad -> internal RO/TRNG junction)
    io_secondary_5p0 u_esd_analog_out (
        `ifdef USE_POWER_PINS
        .VDD(VDD),
        .VSS(GND),
        `endif
        .ASIG5V(analog_raw_out),
        .to_gate(raw_trng_sig)
    );

    // Analog Macro Instance
    ring_oscillator_final u_analog (
        `ifdef USE_POWER_PINS
        .VDD(VDD),
        .GND(GND),
        `endif
        .VinVCO(vin_vco_core),
        .VO(raw_trng_sig)
    );

    // Digital Core Instance
    trng_top u_digital (
        `ifdef USE_POWER_PINS
        .vccd1(VDD),
        .vssd1(GND),
        `endif
        .clk(clk),
        .rst_n(rst_n),
        .enable(~test_mode_en),
        .trng_async(raw_trng_sig),
        .uart_tx(trng_out),
        .uart_busy(uart_busy_w),
        .apt_pass(apt_pass_w),
        .rct_pass(rct_pass_w)
    );

endmodule
