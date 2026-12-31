s_getreg_b32 s3, hwreg(HW_REG_HW_ID1)
s_and_b32 s2, s2, 0xf
s_lshl_b32 s2, s2, 5
v_add_nc_u32_e32 v1, s2, v0
v_and_b32_e32 v1, 0x1ff, v1
v_lshlrev_b32_e32 v2, 3, v1
v_add_nc_u32_e32 v3, 0x208000, v2
v_add_nc_u32_e32 v6, 0x20a000, v2
global_load_dword v4, v3, s[0:1]
global_load_dword v5, v6, s[0:1]
s_waitcnt vmcnt(0)
v_add_f32_e32 v4, v4, v5
v_mov_b32_e32 v5, s3
global_store_dwordx2 v2, v[4:5], s[0:1]
v_add_nc_u32_e32 v3, 0x20c000, v2
global_store_dwordx2 v3, v[4:5], s[0:1]
s_endpgm
