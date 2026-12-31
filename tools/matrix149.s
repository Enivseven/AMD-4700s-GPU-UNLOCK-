s_getreg_b32 s3, hwreg(HW_REG_HW_ID1)
s_and_b32 s2, s2, 0xf
s_lshl_b32 s2, s2, 5
v_add_nc_u32_e32 v1, s2, v0
v_and_b32_e32 v1, 0x1ff, v1
v_lshlrev_b32_e32 v2, 3, v1
v_and_b32_e32 v3, 0xf80, v2
v_and_b32_e32 v6, 0x878, v2
v_add_nc_u32_e32 v3, 0x41000, v3
v_add_nc_u32_e32 v6, 0x41004, v6
v_mov_b32_e32 v4, 0
s_mov_b32 s2, 16
.Ldot:
global_load_dword v5, v3, s[0:1]
global_load_dword v7, v6, s[0:1]
s_waitcnt vmcnt(0)
v_mul_f32_e32 v5, v5, v7
v_add_f32_e32 v4, v4, v5
v_add_nc_u32_e32 v3, 8, v3
v_add_nc_u32_e32 v6, 128, v6
s_sub_u32 s2, s2, 1
s_cmp_lg_u32 s2, 0
s_cbranch_scc1 .Ldot
v_mov_b32_e32 v5, s3
global_store_dwordx2 v2, v[4:5], s[0:1]
s_endpgm
