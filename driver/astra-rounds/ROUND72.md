# Rounds 70–72 · Powered GC and MMHUB trial

[Prior driver](round70-run.log) · [Unbound reads](round70-live.txt) · [Early diagnostic](round71-run.log) · [MMHUB trial](round72-run.log)

On boot afdcb1f3 the earlier module reached GFX and reported four WGP masks of 0x1f. PRIME returned op 2 and unhalt failed. Three subsequent passive captures returned all ones in GC. The direct driver profile used discovery 2, IP block mask 239, direct firmware loading and CPU VM updates. It listed six blocks and disabled SDMA at index 4. The earlier PSP profile's mask and block indices are different.

With the Round 68 module and the direct profile, FB was already 0x460 before early IP setup. GRBM_STATUS2 was 0x50118008. Both before and after early setup, absolute 0x277a and 0x277b read zero, MISC was 0x0de03ff0 and credits were 0x3f3f3f4f. The diagnostic deliberately exited with −125. A failed passive read after unbind therefore does not predict whether the next bound probe can read GC.

The next probe enabled MMHUB synchronization. GFXHUB verified 0x460–0x46f and MMHUB base changed from 0 to 0x460 with matching readback. The same 0x277b zero was present before reset, after reset and after golden programming, then in all 16 indexed views across four phases. These may alias. Neither MISC nor burst matched the BC-250 sample. PRIME still returned op 2 after 50,000 iterations. CPG recorded four TCIU sends. The subsequent CP unhalt failed and the probe returned −110. Correcting the MMHUB range alone did not resolve this failure.
