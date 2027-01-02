import unittest
from telemetry import decode, rail, temperatures, SENSORS
class Decode(unittest.TestCase):
    def test_idle(self):
        r=decode('01640046 011e0014 0000000f 68000000 01890053')
        self.assertEqual((r['gfx']['idd_raw'],r['gfx']['volts'],r['gfx_cmd_v']),(70,.925,.9))
        self.assertEqual((r['cpu']['idd_raw'],r['cpu']['volts']),(20,1.3625))
        self.assertTrue(r['locked'])
        self.assertEqual(r['did'],24)
        self.assertIsNone(r['gfx']['amps'])
        self.assertIsNone(r['cpu']['amps'])
    def test_scales(self):
        r=decode('01640046 011e0014 0000000f 68000000 01890053',25.5,51)
        self.assertAlmostEqual(r['gfx']['amps'],7)
        self.assertAlmostEqual(r['cpu']['amps'],4)
        for val in [0,-1,float('nan'),float('inf')]:
            with self.assertRaises(ValueError):rail(0x01640046,val)
    def test_off(self):
        r=decode('01f80000 011e0014 0000000e ff000000 00000000',10)
        self.assertIsNone(r['gfx']['volts'])
        self.assertIsNone(r['gfx']['amps'])
        self.assertIsNone(r['gfx_cmd_v'])
        self.assertIsNone(decode('01f70000 011e0014 0000000e ff000000 00000000',10)['gfx']['amps'])
    def test_invalid(self):
        for text in ['','00000000','ffffffff '*5,'01640046 '*4+'bad-value']:
            with self.assertRaises(ValueError):decode(text)
    def test_diodes(self):
        self.assertEqual(len(set(SENSORS)),32)
        self.assertEqual(SENSORS[0::8],[0x59838,0x59874,0x598c8,0x59904])
        self.assertEqual(temperatures('00324d25 '*32),[51.5]*32)
if __name__=='__main__':unittest.main()
