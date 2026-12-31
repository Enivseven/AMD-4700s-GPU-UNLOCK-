s_getreg_b32 s3, hwreg(HW_REG_HW_ID1)
s_and_b32 s2, s2, 0x3ff
s_lshl_b32 s2, s2, 5
v_add_nc_u32_e32 v1, s2, v0
v_and_b32_e32 v1, 0x7fff, v1
v_lshlrev_b32_e32 v2, 3, v1
v_and_b32_e32 v0, 0x7f, v1
v_lshrrev_b32_e32 v1, 7, v1
v_mov_b32_e32 v7, 0x15300000
v_mul_lo_u32 v3, v0, v7
v_mov_b32_e32 v7, 0x15300001
v_mul_lo_u32 v6, v1, v7
v_add_nc_u32_e32 v3, v6, v3
v_add_nc_u32_e32 v3, 0x15300002, v3
v_mov_b32_e32 v7, 0x15300003
v_mul_lo_u32 v4, v0, v7
v_mov_b32_e32 v7, 0x15300004
v_mul_lo_u32 v6, v1, v7
v_add_nc_u32_e32 v4, v6, v4
v_add_nc_u32_e32 v4, 0x15300005, v4
v_mov_b32_e32 v7, 0x15300006
v_mul_lo_u32 v5, v0, v7
v_mov_b32_e32 v7, 0x15300007
v_mul_lo_u32 v6, v1, v7
v_add_nc_u32_e32 v5, v6, v5
v_add_nc_u32_e32 v5, 0x15300008, v5
v_or_b32_e32 v6, v3, v4
v_or_b32_e32 v6, v6, v5
v_ashrrev_i32_e32 v6, 31, v6
v_mov_b32_e32 v7, 0x15300009
v_mul_lo_u32 v3, v3, v7
v_lshrrev_b32_e32 v3, 16, v3
v_mul_lo_u32 v4, v4, v7
v_lshrrev_b32_e32 v4, 16, v4
v_mul_lo_u32 v5, v5, v7
v_lshrrev_b32_e32 v5, 16, v5
v_lshlrev_b32_e32 v4, 8, v4
v_lshlrev_b32_e32 v5, 16, v5
v_or_b32_e32 v4, v3, v4
v_or_b32_e32 v4, v5, v4
v_or_b32_e32 v4, 0xff000000, v4
v_mov_b32_e32 v7, 0xff1e0f0a
v_bfi_b32 v4, v6, v7, v4
v_mov_b32_e32 v5, s3
global_store_dwordx2 v2, v[4:5], s[0:1]
s_endpgm
