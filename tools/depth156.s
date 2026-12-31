s_getreg_b32 s3, hwreg(HW_REG_HW_ID1)
s_and_b32 s2, s2, 0x3ff
s_lshl_b32 s2, s2, 5
v_add_nc_u32_e32 v1, s2, v0
v_and_b32_e32 v1, 0x7fff, v1
v_lshlrev_b32_e32 v2, 3, v1
v_and_b32_e32 v0, 0x7f, v1
v_lshrrev_b32_e32 v1, 7, v1
v_mov_b32_e32 v8, 0xffffc000
v_mov_b32_e32 v9, 1
v_mov_b32_e32 v10, 0xff1e0f0a
v_mov_b32_e32 v7, 0x15600000
v_mul_lo_u32 v3, v0, v7
v_mov_b32_e32 v7, 0x15600001
v_mul_lo_u32 v6, v1, v7
v_add_nc_u32_e32 v3, v6, v3
v_add_nc_u32_e32 v3, 0x15600002, v3
v_mov_b32_e32 v7, 0x15600003
v_mul_lo_u32 v4, v0, v7
v_mov_b32_e32 v7, 0x15600004
v_mul_lo_u32 v6, v1, v7
v_add_nc_u32_e32 v4, v6, v4
v_add_nc_u32_e32 v4, 0x15600005, v4
v_mov_b32_e32 v7, 0x15600006
v_mul_lo_u32 v5, v0, v7
v_mov_b32_e32 v7, 0x15600007
v_mul_lo_u32 v6, v1, v7
v_add_nc_u32_e32 v5, v6, v5
v_add_nc_u32_e32 v5, 0x15600008, v5
v_or_b32_e32 v6, v3, v4
v_or_b32_e32 v6, v6, v5
v_ashrrev_i32_e32 v6, 31, v6
v_mov_b32_e32 v7, 0x1560000a
v_mul_lo_u32 v7, v3, v7
v_mov_b32_e32 v11, 0x1560000b
v_mul_lo_u32 v11, v4, v11
v_add_nc_u32_e32 v7, v11, v7
v_mov_b32_e32 v11, 0x1560000c
v_mul_lo_u32 v11, v5, v11
v_add_nc_u32_e32 v7, v11, v7
v_mov_b32_e32 v11, 0xc0000000
v_bfi_b32 v7, v6, v11, v7
v_mov_b32_e32 v11, 0x1560000d
v_mul_lo_u32 v12, v7, v9
v_mul_hi_i32 v13, v7, v9
v_mul_lo_u32 v14, v8, v11
v_mul_hi_i32 v15, v8, v11
v_cmp_gt_i64_e32 vcc_lo, v[12:13], v[14:15]
v_cndmask_b32_e32 v8, v8, v7, vcc_lo
v_cndmask_b32_e32 v9, v9, v11, vcc_lo
v_mov_b32_e32 v7, 0x15600009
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
v_cndmask_b32_e32 v10, v10, v4, vcc_lo
v_mov_b32_e32 v7, 0x1560000e
v_mul_lo_u32 v3, v0, v7
v_mov_b32_e32 v7, 0x1560000f
v_mul_lo_u32 v6, v1, v7
v_add_nc_u32_e32 v3, v6, v3
v_add_nc_u32_e32 v3, 0x15600010, v3
v_mov_b32_e32 v7, 0x15600011
v_mul_lo_u32 v4, v0, v7
v_mov_b32_e32 v7, 0x15600012
v_mul_lo_u32 v6, v1, v7
v_add_nc_u32_e32 v4, v6, v4
v_add_nc_u32_e32 v4, 0x15600013, v4
v_mov_b32_e32 v7, 0x15600014
v_mul_lo_u32 v5, v0, v7
v_mov_b32_e32 v7, 0x15600015
v_mul_lo_u32 v6, v1, v7
v_add_nc_u32_e32 v5, v6, v5
v_add_nc_u32_e32 v5, 0x15600016, v5
v_or_b32_e32 v6, v3, v4
v_or_b32_e32 v6, v6, v5
v_ashrrev_i32_e32 v6, 31, v6
v_mov_b32_e32 v7, 0x15600018
v_mul_lo_u32 v7, v3, v7
v_mov_b32_e32 v11, 0x15600019
v_mul_lo_u32 v11, v4, v11
v_add_nc_u32_e32 v7, v11, v7
v_mov_b32_e32 v11, 0x1560001a
v_mul_lo_u32 v11, v5, v11
v_add_nc_u32_e32 v7, v11, v7
v_mov_b32_e32 v11, 0xc0000000
v_bfi_b32 v7, v6, v11, v7
v_mov_b32_e32 v11, 0x1560001b
v_mul_lo_u32 v12, v7, v9
v_mul_hi_i32 v13, v7, v9
v_mul_lo_u32 v14, v8, v11
v_mul_hi_i32 v15, v8, v11
v_cmp_gt_i64_e32 vcc_lo, v[12:13], v[14:15]
v_cndmask_b32_e32 v8, v8, v7, vcc_lo
v_cndmask_b32_e32 v9, v9, v11, vcc_lo
v_mov_b32_e32 v7, 0x15600017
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
v_cndmask_b32_e32 v10, v10, v4, vcc_lo
v_mov_b32_e32 v7, 0x1560001c
v_mul_lo_u32 v3, v0, v7
v_mov_b32_e32 v7, 0x1560001d
v_mul_lo_u32 v6, v1, v7
v_add_nc_u32_e32 v3, v6, v3
v_add_nc_u32_e32 v3, 0x1560001e, v3
v_mov_b32_e32 v7, 0x1560001f
v_mul_lo_u32 v4, v0, v7
v_mov_b32_e32 v7, 0x15600020
v_mul_lo_u32 v6, v1, v7
v_add_nc_u32_e32 v4, v6, v4
v_add_nc_u32_e32 v4, 0x15600021, v4
v_mov_b32_e32 v7, 0x15600022
v_mul_lo_u32 v5, v0, v7
v_mov_b32_e32 v7, 0x15600023
v_mul_lo_u32 v6, v1, v7
v_add_nc_u32_e32 v5, v6, v5
v_add_nc_u32_e32 v5, 0x15600024, v5
v_or_b32_e32 v6, v3, v4
v_or_b32_e32 v6, v6, v5
v_ashrrev_i32_e32 v6, 31, v6
v_mov_b32_e32 v7, 0x15600026
v_mul_lo_u32 v7, v3, v7
v_mov_b32_e32 v11, 0x15600027
v_mul_lo_u32 v11, v4, v11
v_add_nc_u32_e32 v7, v11, v7
v_mov_b32_e32 v11, 0x15600028
v_mul_lo_u32 v11, v5, v11
v_add_nc_u32_e32 v7, v11, v7
v_mov_b32_e32 v11, 0xc0000000
v_bfi_b32 v7, v6, v11, v7
v_mov_b32_e32 v11, 0x15600029
v_mul_lo_u32 v12, v7, v9
v_mul_hi_i32 v13, v7, v9
v_mul_lo_u32 v14, v8, v11
v_mul_hi_i32 v15, v8, v11
v_cmp_gt_i64_e32 vcc_lo, v[12:13], v[14:15]
v_cndmask_b32_e32 v8, v8, v7, vcc_lo
v_cndmask_b32_e32 v9, v9, v11, vcc_lo
v_mov_b32_e32 v7, 0x15600025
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
v_cndmask_b32_e32 v10, v10, v4, vcc_lo
v_mov_b32_e32 v7, 0x1560002a
v_mul_lo_u32 v3, v0, v7
v_mov_b32_e32 v7, 0x1560002b
v_mul_lo_u32 v6, v1, v7
v_add_nc_u32_e32 v3, v6, v3
v_add_nc_u32_e32 v3, 0x1560002c, v3
v_mov_b32_e32 v7, 0x1560002d
v_mul_lo_u32 v4, v0, v7
v_mov_b32_e32 v7, 0x1560002e
v_mul_lo_u32 v6, v1, v7
v_add_nc_u32_e32 v4, v6, v4
v_add_nc_u32_e32 v4, 0x1560002f, v4
v_mov_b32_e32 v7, 0x15600030
v_mul_lo_u32 v5, v0, v7
v_mov_b32_e32 v7, 0x15600031
v_mul_lo_u32 v6, v1, v7
v_add_nc_u32_e32 v5, v6, v5
v_add_nc_u32_e32 v5, 0x15600032, v5
v_or_b32_e32 v6, v3, v4
v_or_b32_e32 v6, v6, v5
v_ashrrev_i32_e32 v6, 31, v6
v_mov_b32_e32 v7, 0x15600034
v_mul_lo_u32 v7, v3, v7
v_mov_b32_e32 v11, 0x15600035
v_mul_lo_u32 v11, v4, v11
v_add_nc_u32_e32 v7, v11, v7
v_mov_b32_e32 v11, 0x15600036
v_mul_lo_u32 v11, v5, v11
v_add_nc_u32_e32 v7, v11, v7
v_mov_b32_e32 v11, 0xc0000000
v_bfi_b32 v7, v6, v11, v7
v_mov_b32_e32 v11, 0x15600037
v_mul_lo_u32 v12, v7, v9
v_mul_hi_i32 v13, v7, v9
v_mul_lo_u32 v14, v8, v11
v_mul_hi_i32 v15, v8, v11
v_cmp_gt_i64_e32 vcc_lo, v[12:13], v[14:15]
v_cndmask_b32_e32 v8, v8, v7, vcc_lo
v_cndmask_b32_e32 v9, v9, v11, vcc_lo
v_mov_b32_e32 v7, 0x15600033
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
v_cndmask_b32_e32 v10, v10, v4, vcc_lo
v_mov_b32_e32 v4, v10
v_mov_b32_e32 v5, s3
global_store_dwordx2 v2, v[4:5], s[0:1]
s_endpgm
