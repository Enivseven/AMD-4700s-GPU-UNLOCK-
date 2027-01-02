// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/pci.h>
#include <asm/amd/node.h>

/* Fixed sensor list only. Share the kernel SMN lock with k10temp. */
static int show_diodes(char *buf, const struct kernel_param *kp)
{
	static const u32 base[] = {0x59838, 0x59874, 0x598c8, 0x59904};
	int n = 0, i, j;
	for (i = 0; i < ARRAY_SIZE(base); i++) {
		for (j = 0; j < 8; j++) {
			u32 val;
			int rc = amd_smn_read(0, base[i] + 4*j, &val);

			if (rc || !val || val == U32_MAX)
				return -EIO;
			n += scnprintf(buf+n, PAGE_SIZE-n, "%08x%c", val,
					i == 3 && j == 7 ? '\n' : ' ');
		}
	}
	return n;
}
static const struct kernel_param_ops diode_ops = { .get = show_diodes };
module_param_cb(raw, &diode_ops, NULL, 0444);
static int show_rails(char *buf, const struct kernel_param *kp)
{
	static const u32 addr[] = {0x5a00c, 0x5a010, 0x5a000, 0x5a058, 0x5f920};
	int n = 0, i;

	for (i = 0; i < ARRAY_SIZE(addr); i++) {
		u32 val;
		int rc = amd_smn_read(0, addr[i], &val);

		if (rc || val == U32_MAX)
			return -EIO;
		n += scnprintf(buf+n, PAGE_SIZE-n, "%08x%c", val,
			       i == ARRAY_SIZE(addr)-1 ? '\n' : ' ');
	}
	return n;
}
static const struct kernel_param_ops rail_ops = { .get = show_rails };
module_param_cb(rails, &rail_ops, NULL, 0444);
static int __init diode_init(void)
{
	struct pci_dev *p = pci_get_domain_bus_and_slot(0, 1, PCI_DEVFN(0, 0));
	bool match = p && p->vendor == PCI_VENDOR_ID_ATI && p->device == 0x13fd;

	pci_dev_put(p);
	return match ? 0 : -ENODEV;
}
static void __exit diode_exit(void) {}
module_init(diode_init);
module_exit(diode_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("4700S fixed read-only thermal and rail samples");
