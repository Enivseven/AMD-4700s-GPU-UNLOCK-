#ifndef SMN_ACCESS_H
#define SMN_ACCESS_H

#include <linux/module.h>
#include <linux/kernel.h>
#include <linux/init.h>
#include <linux/fs.h>
#include <linux/uaccess.h>
#include <linux/miscdevice.h>
#include <linux/io.h>
#include <linux/pci.h>
#include <linux/slab.h>

#define DEVICE_NAME "smn_access"
#define CLASS_NAME  "smn_access"

// SMN register addresses based on AMD documentation
#define SMU_ADDR_CTRL     0x0100b00c
#define SMU_ADDR_HANDSHAKE 0x0100b034

// Bit definitions
#define BIT0 0x1
#define BIT1 0x2
#define BIT2 0x4

// SMU command codes
#define SMU_CMD_STARTUP_TRANS 0x75767570

// Structure for register access
struct smn_registers {
    unsigned long ctrl_addr;
    unsigned long handshake_addr;
};

// Function prototypes
int smn_write_register(unsigned long addr, u32 value);
u32 smn_read_register(unsigned long addr);
int smn_set_bit(unsigned long addr, u32 bit_mask);
int smn_clear_bit(unsigned long addr, u32 bit_mask);
int smn_wait_bit(unsigned long addr, u32 bit_mask, u32 timeout_ms);
int smn_handshake_sequence(void);

#endif
