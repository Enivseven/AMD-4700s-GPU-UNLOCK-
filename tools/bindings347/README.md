# vkQuake startup binding checks

Run `python3 -I test.py` for offline consistency checks or `python3 -I validate.py recording.log reference.log` with the private diagnostic logs. The comparison covers one specific padded 320×240 startup profile. It reads text only. Stock logs lack these markers.

The eight BACK347 flags indicate whether an update was found, eight auxiliary words matched at draw recording, global tracking was enabled, the allocation was local, the object carried the global-list flag, the whole byte span fit the object, the reconstructed address matched the binding base, and the regular per-set slot was used directly. Local objects use kernel tracking. The check accepts either local or global-list flags under global tracking and requires the same flags in the two streams.

The two numeric image fields after the pitch are byte span and descriptor control. The last three flags indicate a nonempty span, a set within its descriptor pool, and four-byte alignment. The vertex profile checks declared sizes and record counts against the expected 24-byte layout. The reference capture ends at the third completed fence for this comparison. The script cannot verify page tables, fence progress on the recording device or the source of a hang.
