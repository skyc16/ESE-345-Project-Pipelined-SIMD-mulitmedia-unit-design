entity ta_tb is end entity;
architecture test of ta_tb is
begin
    demo : entity work.pipeline_tb
        generic map (program_file => "ta_program.txt",
                     expected_file => "ta_expected.txt",
                     check_smoke_timing => false,
                     check_full_coverage => true);
end architecture;
