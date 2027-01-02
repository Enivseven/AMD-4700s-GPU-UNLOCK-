/* GFX10 raw descriptors carry byte length in dword 2. Bound row arithmetic
 * before relying on its 32-bit result. Mip bases use 12 bits in 64-texel units. */
static nir_def *
cyan_level_fits336(nir_builder *b, nir_def *a, bool mip)
{
   nir_def *w = nir_channel(b, a, 4), *h = nir_channel(b, a, 5);
   nir_def *pitch = nir_channel(b, a, 6);
   nir_def *base = mip ? nir_channel(b, a, 7) : nir_imm_int(b, 0);
   nir_def *rows = nir_iadd_imm(b, h, -1);
   nir_def *ok = nir_ult_imm(b, rows, 16384);
   ok = nir_iand(b, ok, nir_ult_imm(b, nir_iadd_imm(b, w, -1), 16384));
   ok = nir_iand(b, ok, nir_uge(b, pitch, w));
   ok = nir_iand(b, ok, nir_ult_imm(b, pitch, 65536));
   ok = nir_iand(b, ok, nir_ult_imm(b, base, 1 << 18));
   nir_def *end = nir_iadd(b, base, nir_iadd(b, w, nir_imul(b, rows, pitch)));
   return nir_iand(b, ok, nir_uge(b, nir_ushr_imm(b, nir_channel(b, a, 2), 2), end));
}

